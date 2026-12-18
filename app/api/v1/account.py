from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.serializers import tenant_to_dict, usage_to_dict
from app.core.config import settings
from app.core.deps import get_current_tenant, get_db
from app.models.database import Tenant
from app.repositories import get_repository

router = APIRouter(
    prefix=f"{settings.API_V1_PREFIX}/account",
    tags=["Account"],
)


@router.get("/me", summary="Current tenant account and usage summary")
async def get_me(
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    summary = await get_repository(db).get_tenant_usage_summary(tenant.id)
    return {
        "tenant": tenant_to_dict(tenant),
        "summary": summary,
        "limits": {
            "rate_limit_per_minute": settings.RATE_LIMIT_PER_MINUTE,
            "credits_per_request": settings.CREDITS_PER_REQUEST,
            "max_image_mb": settings.MAX_IMAGE_MB,
            "max_document_mb": settings.MAX_DOCUMENT_MB,
            "max_pdf_pages": settings.MAX_PDF_PAGES,
            "supported_formats": [
                "jpeg",
                "png",
                "webp",
                "pdf",
                "xlsx",
                "xls",
                "csv",
                "docx",
                "doc",
            ],
            "max_target_fields": 25,
            "provider": settings.AI_PROVIDER.value,
            "model": settings.ai_model,
        },
    }


@router.get("/usage", summary="Recent usage logs for the current tenant")
async def get_my_usage(
    limit: int = Query(default=50, ge=1, le=200),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    rows = await get_repository(db).list_usage(tenant_id=tenant.id, limit=limit)
    return {"items": [usage_to_dict(row) for row in rows]}
