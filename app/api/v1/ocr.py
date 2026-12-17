from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.file. import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List
import io

from app.models.database import Tenant, ApiKey
from app.services.ollama_ocr import perform_ocr
from app.services.quota_manager import QuotaManager
from app.core.deps import get_db, get_current_api_key

router = APIRouter(prefix="/v1/ocr", tags=["OCR"])

@router.post("/process")
async def process_ocr(
    file: UploadFile,
    target_fields: str,
    db: AsyncSession = Depends(get_db),
    api_key: ApiKey = Depends(get_current_api_key)
):
    # 1. Read file content
    content = await file.read()
    
    # 2. Identify Tenant
    # The current implementation assumes the API key is linked to a tenant
    # We need to ensure the tenant exists and is active
    tenant = await db.get(Tenant, api_key.tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    # 3. Perform OCR with Quota/Rate Limit checks
    try:
        result = await perform_ocr(
            session=db,
            tenant_id=tenant.id,
            image_bytes=content,
            target_fields=target_fields
        )
        return result
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
