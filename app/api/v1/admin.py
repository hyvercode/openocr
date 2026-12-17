import secrets
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.serializers import (
    api_key_to_dict,
    tenant_stats_to_dict,
    tenant_to_dict,
    usage_to_dict,
)
from app.core.config import settings
from app.core.deps import get_db
from app.core.security import generate_api_key, hash_api_key
from app.repositories import get_repository
from app.schemas.admin import (
    ApiKeyCreateRequest,
    ApiKeyUpdateRequest,
    TenantCreateRequest,
    TenantUpdateRequest,
)

router = APIRouter(
    prefix=f"{settings.API_V1_PREFIX}/admin",
    tags=["Admin"],
    dependencies=[],
)


def require_admin(
    x_admin_key: Optional[str] = Header(default=None, alias="X-Admin-Key"),
) -> None:
    if not x_admin_key or not secrets.compare_digest(
        x_admin_key, settings.ADMIN_API_KEY
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin key",
        )


@router.get("/stats", summary="Global portal statistics")
async def get_stats(
    _: None = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    return await get_repository(db).get_global_stats()


@router.get("/tenants", summary="List tenants with usage stats")
async def list_tenants(
    _: None = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    rows = await get_repository(db).list_tenants_with_stats()
    return {"items": [tenant_stats_to_dict(row) for row in rows]}


@router.post(
    "/tenants",
    status_code=status.HTTP_201_CREATED,
    summary="Create a tenant and its first API key",
)
async def create_tenant(
    payload: TenantCreateRequest,
    _: None = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    repo = get_repository(db)
    if await repo.get_tenant_by_name(payload.name) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Tenant name already exists",
        )

    raw_api_key = generate_api_key()
    tenant, api_key = await repo.create_tenant_with_api_key(
        name=payload.name,
        key_name=payload.key_name,
        key_hash=hash_api_key(raw_api_key),
        credits=payload.credits,
    )
    await db.commit()
    await db.refresh(tenant)
    await db.refresh(api_key)

    return {
        "tenant": tenant_to_dict(tenant),
        "api_key": raw_api_key,
        "key": api_key_to_dict(api_key),
    }


@router.get("/tenants/{tenant_id}", summary="Tenant detail, keys and usage")
async def get_tenant(
    tenant_id: int,
    _: None = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    repo = get_repository(db)
    tenant = await repo.get_tenant_by_id(tenant_id)
    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found"
        )

    keys = await repo.list_api_keys(tenant_id)
    summary = await repo.get_tenant_usage_summary(tenant_id)
    usage = await repo.list_usage(tenant_id=tenant_id, limit=25)

    return {
        "tenant": tenant_to_dict(tenant),
        "summary": summary,
        "keys": [api_key_to_dict(key) for key in keys],
        "usage": [usage_to_dict(row) for row in usage],
    }


@router.patch("/tenants/{tenant_id}", summary="Update tenant credits or status")
async def update_tenant(
    tenant_id: int,
    payload: TenantUpdateRequest,
    _: None = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    repo = get_repository(db)
    tenant = await repo.get_tenant_by_id(tenant_id)
    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found"
        )

    if payload.name is not None and payload.name != tenant.name:
        duplicate = await repo.get_tenant_by_name(payload.name)
        if duplicate is not None and duplicate.id != tenant_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Tenant name already exists",
            )

    if (
        payload.name is not None
        or payload.credits is not None
        or payload.is_active is not None
    ):
        tenant = await repo.update_tenant(
            tenant_id,
            name=payload.name,
            credits=payload.credits,
            is_active=payload.is_active,
        )

    if payload.credit_delta is not None:
        credits = await repo.adjust_credits(tenant_id, payload.credit_delta)
        if credits is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Credit adjustment would make credits negative",
            )

    await db.commit()
    await db.refresh(tenant)
    return {"tenant": tenant_to_dict(tenant)}


@router.post(
    "/tenants/{tenant_id}/keys",
    status_code=status.HTTP_201_CREATED,
    summary="Create an additional API key for a tenant",
)
async def create_tenant_key(
    tenant_id: int,
    payload: ApiKeyCreateRequest,
    _: None = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    repo = get_repository(db)
    tenant = await repo.get_tenant_by_id(tenant_id)
    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found"
        )

    raw_api_key = generate_api_key()
    api_key = await repo.create_api_key(
        tenant_id=tenant_id,
        key_name=payload.key_name,
        key_hash=hash_api_key(raw_api_key),
    )
    await db.commit()
    await db.refresh(api_key)
    return {"api_key": raw_api_key, "key": api_key_to_dict(api_key)}


@router.patch("/keys/{key_id}", summary="Activate or deactivate an API key")
async def update_api_key(
    key_id: int,
    payload: ApiKeyUpdateRequest,
    _: None = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    repo = get_repository(db)
    api_key = await repo.set_api_key_active(key_id, payload.is_active)
    if api_key is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="API key not found"
        )
    await db.commit()
    await db.refresh(api_key)
    return {"key": api_key_to_dict(api_key)}


@router.get("/usage", summary="Recent usage logs across tenants")
async def list_usage(
    tenant_id: Optional[int] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    _: None = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    rows = await get_repository(db).list_usage(
        tenant_id=tenant_id, limit=limit
    )
    return {"items": [usage_to_dict(row) for row in rows]}
