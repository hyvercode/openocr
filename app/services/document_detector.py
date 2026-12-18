from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.ai_client import AIResponseError, extract_json, generate
from app.services.presets import PRESETS, list_presets
from app.services.quota_manager import QuotaManager

FALLBACK_DOCUMENT_TYPE = "teks_cetak"


def _build_detection_prompt() -> str:
    lines = [
        f"- {preset.id}: {preset.label} — {preset.description}"
        for preset in list_presets()
    ]
    return (
        "You are a document classification engine. Identify which document "
        "preset best matches the provided image. Choose exactly one id from "
        "the following list:\n"
        + "\n".join(lines)
        + "\nReturn ONLY a single JSON object with keys \"document_type\" "
        "(the chosen id) and \"confidence\" (a number between 0 and 1). "
        "Do not include markdown or extra text."
    )


def _normalize_confidence(value: Any) -> float:
    try:
        confidence = float(value)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(1.0, confidence))


async def detect_document_type(
    session: AsyncSession,
    tenant_id: int,
    image_base64: str,
) -> Dict[str, Any]:
    await QuotaManager.enforce(session, tenant_id)

    result = await generate(
        _build_detection_prompt(),
        image_base64=image_base64,
        json_mode=True,
    )

    raw = result["text"]
    tokens_used = int(result.get("tokens_used") or 0)
    model_name = result.get("model") or ""
    try:
        if not isinstance(raw, str) or not raw.strip():
            raise AIResponseError("Model returned an empty detection response.")

        parsed = extract_json(raw)
        if not isinstance(parsed, dict):
            raise AIResponseError("Model returned an unexpected detection result.")
    except AIResponseError:
        await QuotaManager.record_usage(
            session=session,
            tenant_id=tenant_id,
            model_name=model_name,
            request_summary="detect:error",
            tokens_used=tokens_used,
            success=False,
        )
        raise

    detected = parsed.get("document_type")
    if isinstance(detected, str):
        detected = detected.strip().lower()

    preset = PRESETS.get(detected) if detected else None
    if preset is None:
        preset = PRESETS[FALLBACK_DOCUMENT_TYPE]

    confidence = _normalize_confidence(parsed.get("confidence"))

    await QuotaManager.record_usage(
        session=session,
        tenant_id=tenant_id,
        model_name=model_name,
        request_summary=f"detect:{preset.id}",
        tokens_used=tokens_used,
    )

    return {
        "document_type": preset.id,
        "label": preset.label,
        "category": preset.category,
        "description": preset.description,
        "target_fields": preset.target_fields,
        "instructions": preset.instructions,
        "confidence": confidence,
        "model": model_name,
        "tokens_used": tokens_used,
    }
