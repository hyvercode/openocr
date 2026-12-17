import json
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import get_current_tenant, get_db
from app.models.database import Tenant
from app.schemas.ocr import OcrRequest
from app.services.image_guard import ImageValidationError, validate_and_process_image
from app.services.ollama_ocr import OcrError, perform_ocr

logger = logging.getLogger(__name__)

router = APIRouter(prefix=f"{settings.API_V1_PREFIX}/ocr", tags=["OCR"])


def _parse_target_fields(raw: Optional[str]) -> List[str]:
    if not raw or not raw.strip():
        return []

    raw = raw.strip()
    if raw.startswith("["):
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="target_fields must be a valid JSON array or comma-separated list.",
            ) from exc
        if not isinstance(value, list):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="target_fields must be a JSON array or comma-separated list.",
            )
        return value

    return [item.strip() for item in raw.split(",") if item.strip()]


@router.post("/process", summary="Extract fields from a document image")
async def process_ocr(
    request_id: str = Form(..., description="Unique identifier for the request"),
    file: UploadFile = File(..., description="JPEG, PNG or WEBP image"),
    target_fields: Optional[str] = Form(
        None, description="JSON array or comma-separated field names"
    ),
    instructions: Optional[str] = Form(None, description="Extra model instructions"),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    try:
        payload = OcrRequest(
            request_id=request_id,
            target_fields=_parse_target_fields(target_fields),
            instructions=instructions,
        )
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.errors(),
        ) from exc

    try:
        content = await file.read(settings.max_image_bytes + 1)
    finally:
        await file.close()

    try:
        image_base64 = validate_and_process_image(content)
    except ImageValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc

    try:
        result = await perform_ocr(
            session=db,
            tenant_id=tenant.id,
            image_base64=image_base64,
            target_fields=payload.target_fields,
            instructions=payload.instructions,
        )
    except OcrError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        ) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unexpected OCR failure for request %s", payload.request_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        ) from exc

    return {"request_id": payload.request_id, **result}
