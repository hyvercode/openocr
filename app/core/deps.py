from typing import AsyncGenerator, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import bearer_scheme, hash_api_key
from app.models.database import AsyncSessionLocal, Tenant
from app.repositories import get_repository

_AUTH_HEADERS = {"WWW-Authenticate": "Bearer"}


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def get_current_tenant(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> Tenant:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key",
            headers=_AUTH_HEADERS,
        )

    api_key = await get_repository(db).get_active_api_key_by_hash(
        hash_api_key(credentials.credentials)
    )
    if api_key is None or api_key.tenant is None or not api_key.tenant.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
            headers=_AUTH_HEADERS,
        )

    return api_key.tenant
