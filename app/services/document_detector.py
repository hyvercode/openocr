from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.ai_client import AIResponseError, extract_json, generate
from app.services.presets import PRESETS, get_preset, list_presets
from app.services.quota_manager import QuotaManager

FALLBACK_DOCUMENT_TYPE = "teks_cetak"


def _build_detection_prompt(document_text: Optional[str] = None) -> str:
    lines = [
        f"- {preset.id}: {preset.label} — {preset.description}"
        for preset in list_presets()
    ]
    prompt = (
        "You are a document classification engine. Identify which document "
        "preset best matches the provided document. Choose exactly one id from "
        "the following list:\n"
        + "\n".join(lines)
        + "\nReturn ONLY a single JSON object with keys \"document_type\" "
        "(the chosen id) and \"confidence\" (a number between 0 and 1). "
        "Do not include markdown or extra text."
    )
    if document_text:
        prompt += (
            "\nDocument content (extracted text):\n"
            f"{document_text.strip()}"
        )
    return prompt


def _normalize_confidence(value: Any) -> float:
    try:
        confidence = float(value)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(1.0, confidence))


async def detect_document_type(
    session: AsyncSession,
    tenant_id: int,
    image_base64: Optional[str] = None,
    images_base64: Optional[List[str]] = None,
    document_text: Optional[str] = None,
) -> Dict[str, Any]:
    await QuotaManager.enforce(session, tenant_id)

    images: List[str] = list(images_base64 or [])
    if image_base64:
        images.insert(0, image_base64)

    result = await generate(
        _build_detection_prompt(document_text),
        images_base64=images,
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

    preset = get_preset(detected) if detected else None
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
