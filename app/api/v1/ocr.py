import json
import logging
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import get_current_tenant, get_db
from app.models.database import Tenant
from app.schemas.ocr import OcrRequest, TranslateRequest
from app.services.image_guard import ImageValidationError, validate_and_process_image
from app.services.ocr_service import OcrError, perform_ocr
from app.services.presets import get_preset, list_presets
from app.services.translation import translate_text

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


@router.get("/presets", summary="List built-in document presets")
async def get_presets() -> Dict[str, object]:
    return {"presets": [preset.to_dict() for preset in list_presets()]}


@router.post("/process", summary="Extract fields from a document image")
async def process_ocr(
    request_id: str = Form(..., description="Unique identifier for the request"),
    file: UploadFile = File(..., description="JPEG, PNG or WEBP image"),
    target_fields: Optional[str] = Form(
        None, description="JSON array or comma-separated field names"
    ),
    instructions: Optional[str] = Form(None, description="Extra model instructions"),
    document_type: Optional[str] = Form(
        None, description="Optional preset id, e.g. ktp, invoice, surat_jalan"
    ),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    preset = None
    if document_type and document_type.strip():
        preset = get_preset(document_type)
        if preset is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Unknown document_type: {document_type}",
            )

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

    effective_fields = payload.target_fields or (
        list(preset.target_fields) if preset is not None else []
    )
    instruction_parts: List[str] = []
    if preset is not None:
        instruction_parts.append(preset.instructions)
    if payload.instructions:
        instruction_parts.append(payload.instructions)
    effective_instructions = "\n".join(instruction_parts) or None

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
            target_fields=effective_fields,
            instructions=effective_instructions,
            document_type=preset.id if preset is not None else None,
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

    response = {"request_id": payload.request_id, **result}
    if preset is not None:
        response["document_type"] = preset.id
    return response


@router.post("/translate", summary="Translate extracted text")
async def translate_ocr_text(
    payload: TranslateRequest,
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await translate_text(
            session=db,
            tenant_id=tenant.id,
            text=payload.text,
            target_language=payload.target_language,
            source_language=payload.source_language,
        )
    except OcrError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        ) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unexpected translation failure")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        ) from exc
