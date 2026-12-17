import asyncio
import json
import re
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.services.quota_manager import QuotaManager


class OcrError(Exception):
    pass


class OcrUpstreamError(OcrError):
    pass


class OcrResponseError(OcrError):
    pass


_semaphore: Optional[asyncio.Semaphore] = None


def _get_semaphore() -> asyncio.Semaphore:
    global _semaphore
    if _semaphore is None:
        _semaphore = asyncio.Semaphore(settings.OLLAMA_MAX_CONCURRENCY)
    return _semaphore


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


def _extract_json(raw: str) -> Any:
    text = raw.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                pass
        raise OcrResponseError("Model did not return valid JSON.")


async def _call_ollama(payload: Dict[str, Any]) -> Dict[str, Any]:
    url = f"{settings.OLLAMA_BASE_URL}/api/generate"
    last_error: Optional[Exception] = None

    for attempt in range(settings.OLLAMA_MAX_RETRIES + 1):
        try:
            async with _get_semaphore():
                async with httpx.AsyncClient(
                    timeout=settings.OLLAMA_TIMEOUT_SECONDS
                ) as client:
                    response = await client.post(url, json=payload)
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last_error = exc
        else:
            if response.status_code >= 500:
                last_error = OcrUpstreamError(
                    f"OCR provider error ({response.status_code})."
                )
            elif response.status_code >= 400:
                raise OcrUpstreamError(
                    f"OCR provider rejected the request ({response.status_code})."
                )
            else:
                try:
                    return response.json()
                except ValueError as exc:
                    raise OcrResponseError(
                        "OCR provider returned invalid JSON."
                    ) from exc

        if attempt < settings.OLLAMA_MAX_RETRIES:
            await asyncio.sleep(2 ** attempt)

    raise OcrUpstreamError("OCR provider is unavailable.") from last_error


async def perform_ocr(
    session: AsyncSession,
    tenant_id: int,
    image_base64: str,
    target_fields: List[str],
    instructions: Optional[str] = None,
) -> Dict[str, Any]:
    await QuotaManager.enforce(session, tenant_id)

    prompt = _build_prompt(target_fields, instructions)
    payload = {
        "model": settings.OLLAMA_MODEL,
        "prompt": prompt,
        "format": "json",
        "stream": False,
        "options": {"temperature": 0.0},
        "images": [image_base64],
    }

    data = await _call_ollama(payload)

    raw_response = data.get("response")
    if not isinstance(raw_response, str) or not raw_response.strip():
        raise OcrResponseError("Model returned an empty response.")

    parsed = _extract_json(raw_response)
    tokens_used = int(data.get("eval_count") or 0) + int(
        data.get("prompt_eval_count") or 0
    )

    summary = (
        "fields=" + ",".join(target_fields) if target_fields else "fields=all"
    )
    await QuotaManager.record_usage(
        session=session,
        tenant_id=tenant_id,
        model_name=settings.OLLAMA_MODEL,
        request_summary=summary,
        tokens_used=tokens_used,
    )

    return {
        "data": parsed,
        "model": settings.OLLAMA_MODEL,
        "tokens_used": tokens_used,
    }
