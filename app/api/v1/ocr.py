import asyncio
import json
import logging
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import get_current_tenant, get_db
from app.models.database import AsyncSessionLocal, Tenant
from app.schemas.ocr import OcrRequest, TranslateRequest
from app.services.document_detector import detect_document_type
from app.services.document_loader import (
    DocumentValidationError,
    ProcessedDocument,
    load_document,
)
from app.services.model_verification import MODEL_VERIFICATION
from app.services.ocr_service import OcrError, perform_ocr
from app.services.presets import OcrPreset, get_preset, list_presets
from app.services.translation import translate_text

logger = logging.getLogger(__name__)

router = APIRouter(prefix=f"{settings.API_V1_PREFIX}/ocr", tags=["OCR"])


def _parse_target_fields(raw: Optional[object]) -> List[str]:
    if raw is None:
        return []
    if isinstance(raw, list):
        return raw
    if not isinstance(raw, str):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="target_fields must be a valid JSON array or comma-separated list.",
        )
    if not raw.strip():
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
                detail="target_fields must be a valid JSON array or comma-separated list.",
            )
        return value

    return [item.strip() for item in raw.split(",") if item.strip()]


def _resolve_preset(document_type: Optional[str]) -> Optional[OcrPreset]:
    if not document_type or not document_type.strip():
        return None
    preset = get_preset(document_type)
    if preset is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unknown document_type: {document_type}",
        )
    return preset


def _build_effective_request(
    request_id: str,
    target_fields: Optional[object],
    instructions: Optional[str],
    preset: Optional[OcrPreset],
) -> Tuple[OcrRequest, List[str], Optional[str]]:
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
    return payload, effective_fields, effective_instructions


async def _read_document(file: UploadFile) -> ProcessedDocument:
    max_bytes = max(settings.max_image_bytes, settings.max_document_bytes)
    try:
        content = await file.read(max_bytes + 1)
    finally:
        await file.close()
    return load_document(
        content,
        filename=file.filename,
        content_type=file.content_type,
    )


def _parse_batch_items(
    raw: Optional[str], expected: int
) -> List[Optional[Dict[str, object]]]:
    if not raw or not raw.strip():
        return [None] * expected
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="items must be a valid JSON array.",
        ) from exc
    if not isinstance(data, list):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="items must be a valid JSON array.",
        )
    if len(data) > expected:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="items cannot contain more entries than files.",
        )
    parsed: List[Optional[Dict[str, object]]] = []
    for index in range(expected):
        if index >= len(data) or data[index] is None:
            parsed.append(None)
            continue
        item = data[index]
        if not isinstance(item, dict):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Each entry in items must be an object.",
            )
        parsed.append(item)
    return parsed


async def _prepare_uploads(
    files: List[UploadFile],
) -> List[Tuple[str, ProcessedDocument]]:
    prepared: List[Tuple[str, ProcessedDocument]] = []
    try:
        for file in files:
            filename = file.filename or "file"
            try:
                document = await _read_document(file)
            except DocumentValidationError as exc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"{filename}: {exc}",
                ) from exc
            prepared.append((filename, document))
    finally:
        for file in files:
            try:
                await file.close()
            except Exception:
                pass
    return prepared


@router.get("/presets", summary="List built-in document presets")
async def get_presets() -> Dict[str, object]:
    return {"presets": [preset.to_dict() for preset in list_presets()]}


@router.get("/models/verified", summary="Local OCR models that passed verification")
async def get_verified_models() -> Dict[str, object]:
    return {"models": MODEL_VERIFICATION}


@router.post("/detect", summary="Auto-detect document type")
async def detect_document(
    file: UploadFile = File(
        ...,
        description="JPEG, PNG, WEBP, PDF, XLSX, XLS, or CSV file",
    ),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    try:
        document = await _read_document(file)
    except DocumentValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{file.filename or 'file'}: {exc}",
        ) from exc

    try:
        return await detect_document_type(
            session=db,
            tenant_id=tenant.id,
            images_base64=document.images_base64,
            document_text=document.text,
        )
    except OcrError as exc:
        logger.warning("Document detection provider failure: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        ) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unexpected document detection failure")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        ) from exc


@router.post("/process", summary="Extract fields from a document")
async def process_ocr(
    request_id: str = Form(..., description="Unique identifier for the request"),
    file: UploadFile = File(
        ...,
        description="JPEG, PNG, WEBP, PDF, XLSX, XLS, or CSV file",
    ),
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
    preset = _resolve_preset(document_type)
    payload, effective_fields, effective_instructions = _build_effective_request(
        request_id=request_id,
        target_fields=target_fields,
        instructions=instructions,
        preset=preset,
    )

    try:
        document = await _read_document(file)
    except DocumentValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{file.filename or 'file'}: {exc}",
        ) from exc

    try:
        result = await perform_ocr(
            session=db,
            tenant_id=tenant.id,
            images_base64=document.images_base64,
            document_text=document.text,
            target_fields=effective_fields,
            instructions=effective_instructions,
            document_type=preset.id if preset is not None else None,
        )
    except OcrError as exc:
        logger.warning("OCR provider failure for request %s: %s", payload.request_id, exc)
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


@router.post("/process-batch", summary="Extract fields from multiple documents")
async def process_ocr_batch(
    request_id: str = Form(..., description="Base identifier for the batch"),
    files: List[UploadFile] = File(
        ...,
        description="JPEG, PNG, WEBP, PDF, XLSX, XLS, or CSV files",
    ),
    target_fields: Optional[str] = Form(
        None, description="JSON array or comma-separated field names"
    ),
    instructions: Optional[str] = Form(None, description="Extra model instructions"),
    document_type: Optional[str] = Form(
        None, description="Optional preset id applied to all files"
    ),
    items: Optional[str] = Form(
        None,
        description=(
            "Optional JSON array of per-file settings: "
            '{"document_type", "target_fields", "instructions"}'
        ),
    ),
    tenant: Tenant = Depends(get_current_tenant),
):
    if not files:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one file is required.",
        )
    if len(files) > settings.MAX_FILES_PER_BATCH:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Too many files. Maximum is {settings.MAX_FILES_PER_BATCH}.",
        )

    global_preset = _resolve_preset(document_type)
    base_payload, _, _ = _build_effective_request(
        request_id=request_id,
        target_fields=target_fields,
        instructions=instructions,
        preset=global_preset,
    )
    prepared = await _prepare_uploads(files)
    item_configs = _parse_batch_items(items, len(prepared))

    plans: List[
        Tuple[
            str,
            ProcessedDocument,
            str,
            Optional[OcrPreset],
            List[str],
            Optional[str],
        ]
    ] = []
    for index, (filename, document) in enumerate(prepared):
        if len(prepared) == 1:
            item_request_id = base_payload.request_id
        else:
            item_request_id = f"{base_payload.request_id[:120]}-{index + 1}"

        config = item_configs[index] or {}
        if "document_type" in config:
            item_document_type = config.get("document_type")
            if item_document_type is not None and not isinstance(
                item_document_type, str
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Each item document_type must be a string.",
                )
        else:
            item_document_type = document_type
        item_preset = _resolve_preset(item_document_type)

        item_target_fields = (
            config.get("target_fields")
            if "target_fields" in config
            else target_fields
        )
        item_instructions = (
            config.get("instructions")
            if "instructions" in config
            else instructions
        )
        if item_instructions is not None and not isinstance(item_instructions, str):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Each item instructions must be a string.",
            )

        item_payload, effective_fields, effective_instructions = (
            _build_effective_request(
                request_id=item_request_id,
                target_fields=item_target_fields,
                instructions=item_instructions,
                preset=item_preset,
            )
        )
        if "target_fields" in config:
            effective_fields = list(item_payload.target_fields)

        plans.append(
            (
                filename,
                document,
                item_request_id,
                item_preset,
                effective_fields,
                effective_instructions,
            )
        )

    # Files run concurrently: AsyncSession is not safe for concurrent use,
    # so each file gets its own session. Provider-level parallelism is
    # capped by the semaphore in ai_client (AI_MAX_CONCURRENCY).
    async def _run_plan(
        plan: Tuple[
            str,
            ProcessedDocument,
            str,
            Optional[OcrPreset],
            List[str],
            Optional[str],
        ],
    ) -> Dict[str, object]:
        (
            filename,
            document,
            item_request_id,
            item_preset,
            effective_fields,
            effective_instructions,
        ) = plan
        async with AsyncSessionLocal() as session:
            try:
                result = await perform_ocr(
                    session=session,
                    tenant_id=tenant.id,
                    images_base64=document.images_base64,
                    document_text=document.text,
                    target_fields=effective_fields,
                    instructions=effective_instructions,
                    document_type=item_preset.id if item_preset is not None else None,
                )
            except OcrError as exc:
                logger.warning(
                    "OCR provider failure for request %s: %s", item_request_id, exc
                )
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
                ) from exc
            except HTTPException:
                raise
            except Exception as exc:
                logger.exception(
                    "Unexpected OCR failure for request %s", item_request_id
                )
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Internal server error",
                ) from exc

        item: Dict[str, object] = {
            "filename": filename,
            "request_id": item_request_id,
            **result,
        }
        if item_preset is not None:
            item["document_type"] = item_preset.id
        return item

    plan_results: List[Dict[str, Any]] = await asyncio.gather(
        *(_run_plan(plan) for plan in plans)
    )
    results: List[Dict[str, object]] = list(plan_results)
    total_tokens = sum(int(item.get("tokens_used") or 0) for item in results)

    result_types = {
        item["document_type"]
        for item in results
        if isinstance(item.get("document_type"), str)
    }
    common_type = next(iter(result_types)) if len(result_types) == 1 else None

    return {
        "request_id": base_payload.request_id,
        "document_type": (
            global_preset.id if global_preset is not None else common_type
        ),
        "model": results[0]["model"] if results else None,
        "total_tokens_used": total_tokens,
        "results": results,
    }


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
        logger.warning("Translation provider failure: %s", exc)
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
