import asyncio
import base64
import json
import logging
import re
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import AIProvider, settings

logger = logging.getLogger(__name__)


class AIError(Exception):
    """Base error for AI provider failures."""


class AIUpstreamError(AIError):
    """The upstream provider failed or is unreachable."""


class AIResponseError(AIError):
    """The provider returned an invalid response."""


# Backwards-compatible aliases for code importing the old Ollama names.
OllamaError = AIError
OllamaUpstreamError = AIUpstreamError
OllamaResponseError = AIResponseError


_semaphore: Optional[asyncio.Semaphore] = None
_http_client: Optional[httpx.AsyncClient] = None


def _get_semaphore() -> asyncio.Semaphore:
    global _semaphore
    if _semaphore is None:
        _semaphore = asyncio.Semaphore(settings.ai_max_concurrency)
    return _semaphore


def _get_http_client() -> httpx.AsyncClient:
    global _http_client
    if _http_client is None or _http_client.is_closed:
        max_connections = max(settings.ai_max_concurrency * 2, 10)
        _http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(settings.ai_timeout_seconds),
            limits=httpx.Limits(
                max_connections=max_connections,
                max_keepalive_connections=settings.ai_max_concurrency,
            ),
        )
    return _http_client


async def close_ai_client() -> None:
    global _http_client
    if _http_client is not None:
        await _http_client.aclose()
        _http_client = None


def _strip_think_tags(text: str) -> str:
    return re.sub(
        r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE
    )


def _preview(raw: str, limit: int = 200) -> str:
    collapsed = " ".join(raw.split())
    if len(collapsed) > limit:
        return collapsed[:limit] + "..."
    return collapsed


def _close_json_prefix(s: str) -> Optional[str]:
    """Close an unterminated JSON prefix, or None if it cannot start one."""
    stripped = s.strip()
    if not stripped or stripped[0] not in ("{", "["):
        return None
    stack: List[str] = []
    in_string = False
    escape = False
    for ch in stripped:
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            stack.append("}")
        elif ch == "[":
            stack.append("]")
        elif ch in ("}", "]"):
            if stack and stack[-1] == ch:
                stack.pop()
    out = stripped
    if in_string:
        out += '"'
    out = out.rstrip()
    while out.endswith(","):
        out = out[:-1].rstrip()
    while stack:
        out += stack.pop()
    return out


def _cut_to_last_top_level_comma(s: str) -> Optional[str]:
    """Drop the trailing incomplete entry of a JSON prefix."""
    depth = 0
    in_string = False
    escape = False
    last_comma = -1
    for index, ch in enumerate(s):
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch in ("{", "["):
            depth += 1
        elif ch in ("}", "]"):
            depth = max(0, depth - 1)
        elif ch == "," and depth == 1:
            last_comma = index
    if last_comma == -1:
        return None
    return s[:last_comma]


def _salvage_truncated_json(candidate: str) -> Any:
    """Parse a truncated JSON object/array, keeping complete fields."""
    s = re.sub(r"\s*```\s*$", "", candidate.strip())
    for _ in range(32):
        closed = _close_json_prefix(s)
        if closed is not None:
            try:
                parsed = json.loads(closed)
            except json.JSONDecodeError:
                pass
            else:
                if isinstance(parsed, (dict, list)):
                    return parsed
        cut = _cut_to_last_top_level_comma(s)
        if cut is None:
            break
        s = cut
    raise json.JSONDecodeError("truncated JSON could not be salvaged", candidate, 0)


def extract_json(raw: str) -> Any:
    text = _strip_think_tags(raw).strip()
    if not text:
        raise AIResponseError("Model did not return valid JSON.")

    fenced = re.search(
        r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```",
        text,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if fenced is not None:
        try:
            return json.loads(fenced.group(1))
        except json.JSONDecodeError:
            pass

    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```\s*$", "", text)

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    for open_ch, close_ch in (("{", "}"), ("[", "]")):
        start, end = text.find(open_ch), text.rfind(close_ch)
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                continue
    for open_ch in ("{", "["):
        start = text.find(open_ch)
        if start != -1:
            try:
                return _salvage_truncated_json(text[start:])
            except json.JSONDecodeError:
                continue
    raise AIResponseError(
        f"Model did not return valid JSON. Got: {_preview(raw)}"
    )


def _error_detail(response: httpx.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return ""

    if not isinstance(body, dict):
        return ""

    error = body.get("error")
    if isinstance(error, dict):
        message = error.get("message")
        if isinstance(message, str) and message.strip():
            return f": {message.strip()[:300]}"

    detail = body.get("detail")
    if isinstance(detail, str) and detail.strip():
        return f": {detail.strip()[:300]}"

    return ""


def _retry_after_seconds(response: httpx.Response) -> Optional[float]:
    value = response.headers.get("Retry-After")
    if not value:
        return None
    try:
        return max(0.0, min(float(value), 30.0))
    except ValueError:
        return None


async def _post_json(
    url: str,
    payload: Dict[str, Any],
    headers: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    last_error: Optional[Exception] = None
    retries = settings.ai_max_retries

    for attempt in range(retries + 1):
        retry_delay: Optional[float] = None
        try:
            async with _get_semaphore():
                response = await _get_http_client().post(
                    url, json=payload, headers=headers
                )
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last_error = exc
        else:
            if response.status_code == 429 or response.status_code >= 500:
                last_error = AIUpstreamError(
                    f"AI provider error ({response.status_code})"
                    f"{_error_detail(response)}."
                )
                retry_delay = _retry_after_seconds(response)
            elif response.status_code >= 400:
                raise AIUpstreamError(
                    "AI provider rejected the request "
                    f"({response.status_code}){_error_detail(response)}."
                )
            else:
                try:
                    data = response.json()
                except ValueError as exc:
                    raise AIResponseError(
                        "AI provider returned invalid JSON."
                    ) from exc
                if not isinstance(data, dict):
                    raise AIResponseError(
                        "AI provider returned an unexpected response."
                    )
                return data

        if attempt < retries:
            await asyncio.sleep(
                retry_delay if retry_delay is not None else 2 ** attempt
            )

    if isinstance(last_error, AIUpstreamError):
        reason = str(last_error)
    elif last_error is not None:
        reason = type(last_error).__name__
    else:
        reason = "unknown"

    raise AIUpstreamError(
        "AI provider is unavailable "
        f"(provider={settings.AI_PROVIDER.value}, "
        f"model={settings.ai_model}, reason={reason})."
    ) from last_error


async def _call_ollama(
    prompt: str,
    images_base64: List[str],
    json_mode: bool,
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "model": settings.ai_model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.0,
            "num_ctx": settings.OLLAMA_NUM_CTX,
            "num_predict": settings.OLLAMA_NUM_PREDICT,
        },
    }
    if images_base64:
        payload["images"] = images_base64
    if json_mode:
        payload["format"] = "json"

    data = await _post_json(
        f"{settings.OLLAMA_BASE_URL}/api/generate", payload
    )

    text = data.get("response")
    if not isinstance(text, str) or not text.strip():
        done_reason = data.get("done_reason") or "unknown"
        eval_count = data.get("eval_count") or 0
        raise AIResponseError(
            "Model returned an empty response "
            f"(done_reason={done_reason}, eval_count={eval_count}). "
            "Increase OLLAMA_NUM_CTX/OLLAMA_NUM_PREDICT if the token budget "
            "was exhausted."
        )

    tokens_used = int(data.get("eval_count") or 0) + int(
        data.get("prompt_eval_count") or 0
    )
    return {
        "text": text,
        "tokens_used": tokens_used,
        "model": data.get("model") or settings.ai_model,
        "done_reason": data.get("done_reason"),
    }


def _guess_image_mime(image_base64: str) -> str:
    try:
        head = base64.b64decode(image_base64[:24], validate=False)
    except (ValueError, TypeError):
        return "image/jpeg"

    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head.startswith(b"RIFF") and head[8:12] == b"WEBP":
        return "image/webp"
    return "image/jpeg"


def _build_openai_content(
    prompt: str, images_base64: List[str]
) -> Any:
    if not images_base64:
        return prompt

    content: List[Dict[str, Any]] = [{"type": "text", "text": prompt}]
    for image_base64 in images_base64:
        mime = _guess_image_mime(image_base64)
        content.append(
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:{mime};base64,{image_base64}",
                },
            }
        )
    return content


def _extract_openai_text(data: Dict[str, Any]) -> str:
    choices = data.get("choices")
    if not isinstance(choices, list) or not choices:
        raise AIResponseError("AI provider returned no choices.")

    message = choices[0].get("message") if isinstance(choices[0], dict) else None
    if not isinstance(message, dict):
        raise AIResponseError("AI provider returned an unexpected response.")

    content = message.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: List[str] = []
        for part in content:
            if isinstance(part, dict):
                text = part.get("text")
                if isinstance(text, str):
                    parts.append(text)
        return "".join(parts)
    return ""


async def _call_openai(
    prompt: str,
    images_base64: List[str],
    json_mode: bool,
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "model": settings.ai_model,
        "messages": [
            {
                "role": "user",
                "content": _build_openai_content(prompt, images_base64),
            }
        ],
        "temperature": 0.0,
        "stream": False,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    headers = {"Content-Type": "application/json"}
    if settings.OPENAI_API_KEY:
        headers["Authorization"] = f"Bearer {settings.OPENAI_API_KEY}"

    data = await _post_json(
        f"{settings.OPENAI_BASE_URL}/chat/completions", payload, headers
    )

    text = _extract_openai_text(data)
    if not text.strip():
        raise AIResponseError("Model returned an empty response.")

    usage = data.get("usage") or {}
    tokens_used = usage.get("total_tokens")
    if not isinstance(tokens_used, int):
        tokens_used = int(usage.get("prompt_tokens") or 0) + int(
            usage.get("completion_tokens") or 0
        )

    return {
        "text": text,
        "tokens_used": tokens_used,
        "model": data.get("model") or settings.ai_model,
        "done_reason": None,
    }


async def generate(
    prompt: str,
    *,
    image_base64: Optional[str] = None,
    images_base64: Optional[List[str]] = None,
    json_mode: bool = False,
) -> Dict[str, Any]:
    """Generate text with the configured provider.

    Returns a dict with ``text``, ``tokens_used`` and ``model`` keys.
    """
    images: List[str] = list(images_base64 or [])
    if image_base64:
        images.insert(0, image_base64)
    if settings.AI_PROVIDER == AIProvider.OPENAI:
        return await _call_openai(prompt, images, json_mode)
    return await _call_ollama(prompt, images, json_mode)


async def generate_json(
    prompt: str,
    *,
    image_base64: Optional[str] = None,
    images_base64: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Generate with JSON mode plus one text-only repair retry.

    Vision models such as ``deepseek-ocr`` sometimes return plain OCR
    prose (or a truncated object when the context budget is hit) despite
    ``format=json``. The repair call drops the images and asks the same
    model to reformat its own output, which the text path handles well.
    Returns the ``generate()`` dict with an extra ``parsed`` key.
    """
    images: List[str] = list(images_base64 or [])
    if image_base64:
        images.insert(0, image_base64)

    result = await generate(prompt, images_base64=images, json_mode=True)
    raw = result.get("text") or ""
    try:
        result["parsed"] = extract_json(raw)
        return result
    except AIResponseError as exc:
        first_error = exc
        logger.warning(
            "First JSON parse failed (done_reason=%s): %s",
            result.get("done_reason"),
            _preview(raw),
        )

    repair_prompt = (
        "Convert the following model output into ONLY a single valid JSON "
        "object. Do not include markdown, commentary, or extra text. "
        "Use null for missing values.\n\n"
        f"Model output:\n{raw[:4000]}"
    )
    try:
        repaired = await generate(repair_prompt, json_mode=True)
    except AIError:
        raise first_error from None
    try:
        parsed = extract_json(repaired.get("text") or "")
    except AIResponseError:
        raise first_error from None
    result["text"] = repaired.get("text")
    result["tokens_used"] = int(result.get("tokens_used") or 0) + int(
        repaired.get("tokens_used") or 0
    )
    result["parsed"] = parsed
    return result


async def call_ollama(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Raw Ollama call kept for backwards compatibility."""
    return await _post_json(
        f"{settings.OLLAMA_BASE_URL}/api/generate", payload
    )
