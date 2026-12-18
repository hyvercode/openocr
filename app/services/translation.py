from typing import Any, Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.ai_client import AIResponseError, generate
from app.services.quota_manager import QuotaManager


async def translate_text(
    session: AsyncSession,
    tenant_id: int,
    text: str,
    target_language: str,
    source_language: Optional[str] = None,
) -> Dict[str, Any]:
    await QuotaManager.enforce(session, tenant_id)

    source_hint = (
        f" from {source_language}" if source_language else ""
    )
    prompt = (
        f"Translate the following text{source_hint} to {target_language}. "
        "Preserve line breaks, formatting and numbers. Return only the "
        "translated text without commentary.\n\n"
        f"Text:\n{text}"
    )

    result = await generate(prompt)
    raw = result["text"]
    tokens_used = int(result.get("tokens_used") or 0)
    model_name = result.get("model") or ""
    if not isinstance(raw, str) or not raw.strip():
        await QuotaManager.record_usage(
            session=session,
            tenant_id=tenant_id,
            model_name=model_name,
            request_summary=f"translate->{target_language}:error",
            tokens_used=tokens_used,
            success=False,
        )
        raise AIResponseError("Model returned an empty translation.")

    await QuotaManager.record_usage(
        session=session,
        tenant_id=tenant_id,
        model_name=model_name,
        request_summary=f"translate->{target_language}",
        tokens_used=tokens_used,
    )

    return {
        "translated_text": raw.strip(),
        "target_language": target_language,
        "model": model_name,
        "tokens_used": tokens_used,
    }
