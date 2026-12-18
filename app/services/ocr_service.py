from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.ai_client import (
    AIError,
    AIResponseError,
    AIUpstreamError,
    extract_json,
    generate,
)
from app.services.quota_manager import QuotaManager

OcrError = AIError
OcrUpstreamError = AIUpstreamError
OcrResponseError = AIResponseError


def _build_prompt(
    target_fields: List[str], instructions: Optional[str] = None
) -> str:
    fields = ", ".join(target_fields) if target_fields else "all visible text"
    prompt = (
        "You are an OCR extraction engine. Extract the requested fields from the "
        "provided document image.\n"
        f"Fields to extract: {fields}.\n"
        "Return ONLY a single valid JSON object whose keys are the requested field "
        "names. Use null for fields that are not present. Do not include markdown."
    )
    if instructions:
        prompt += f"\nAdditional instructions: {instructions.strip()}"
    return prompt


async def perform_ocr(
    session: AsyncSession,
    tenant_id: int,
    image_base64: str,
    target_fields: List[str],
    instructions: Optional[str] = None,
    document_type: Optional[str] = None,
) -> Dict[str, Any]:
    await QuotaManager.enforce(session, tenant_id)

    prompt = _build_prompt(target_fields, instructions)
    result = await generate(
        prompt,
        image_base64=image_base64,
        json_mode=True,
    )

    raw_response = result["text"]
    if not isinstance(raw_response, str) or not raw_response.strip():
        raise AIResponseError("Model returned an empty response.")

    tokens_used = int(result.get("tokens_used") or 0)
    model_name = result.get("model") or ""

    fields_summary = (
        "fields=" + ",".join(target_fields) if target_fields else "fields=all"
    )
    summary = (
        f"doc={document_type};{fields_summary}"
        if document_type
        else fields_summary
    )
    try:
        parsed = extract_json(raw_response)
    except AIResponseError:
        await QuotaManager.record_usage(
            session=session,
            tenant_id=tenant_id,
            model_name=model_name,
            request_summary=f"{summary};error=invalid_json",
            tokens_used=tokens_used,
            success=False,
        )
        raise
    await QuotaManager.record_usage(
        session=session,
        tenant_id=tenant_id,
        model_name=model_name,
        request_summary=summary,
        tokens_used=tokens_used,
    )

    return {
        "data": parsed,
        "model": model_name,
        "tokens_used": tokens_used,
    }
