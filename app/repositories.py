from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional, Tuple

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import DatabaseType, settings
from app.models.database import ApiKey, OcrUsageLog, Tenant


class BaseRepository(ABC):
    @abstractmethod
    async def get_tenant_by_name(self, name: str) -> Optional[Tenant]:
        ...

    @abstractmethod
    async def get_active_api_key_by_hash(self, key_hash: str) -> Optional[ApiKey]:
        ...

    @abstractmethod
    async def create_tenant_with_api_key(
        self, name: str, key_name: str, key_hash: str, credits: int
    ) -> Tuple[Tenant, ApiKey]:
        ...

    @abstractmethod
    async def get_tenant_credits(self, tenant_id: int) -> Optional[int]:
        ...

    @abstractmethod
    async def count_usage_since(self, tenant_id: int, since: datetime) -> int:
        ...

    @abstractmethod
    async def deduct_credits(self, tenant_id: int, amount: int) -> bool:
        ...

    @abstractmethod
    async def add_usage_log(
        self,
        tenant_id: int,
        model_name: str,
        request_summary: str,
        tokens_used: int,
        credits_used: int,
        success: bool = True,
    ) -> OcrUsageLog:
        ...


class SQLRepository(BaseRepository):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_tenant_by_name(self, name: str) -> Optional[Tenant]:
        result = await self.session.execute(select(Tenant).where(Tenant.name == name))
        return result.scalars().first()

    async def get_active_api_key_by_hash(self, key_hash: str) -> Optional[ApiKey]:
        stmt = (
            select(ApiKey)
            .options(selectinload(ApiKey.tenant))
            .where(ApiKey.key_hash == key_hash, ApiKey.is_active.is_(True))
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def create_tenant_with_api_key(
        self, name: str, key_name: str, key_hash: str, credits: int
    ) -> Tuple[Tenant, ApiKey]:
        tenant = Tenant(name=name, credits=credits)
        api_key = ApiKey(key_name=key_name, key_hash=key_hash, tenant=tenant)
        self.session.add(tenant)
        await self.session.flush()
        return tenant, api_key

    async def get_tenant_credits(self, tenant_id: int) -> Optional[int]:
        result = await self.session.execute(
            select(Tenant.credits).where(Tenant.id == tenant_id)
        )
        return result.scalar_one_or_none()

    async def count_usage_since(self, tenant_id: int, since: datetime) -> int:
        stmt = (
            select(func.count())
            .select_from(OcrUsageLog)
            .where(
                OcrUsageLog.tenant_id == tenant_id,
                OcrUsageLog.created_at >= since,
            )
        )
        count = await self.session.scalar(stmt)
        return int(count or 0)

    async def deduct_credits(self, tenant_id: int, amount: int) -> bool:
        stmt = (
            update(Tenant)
            .where(Tenant.id == tenant_id, Tenant.credits >= amount)
            .values(credits=Tenant.credits - amount)
        )
        result = await self.session.execute(stmt)
        return result.rowcount == 1

    async def add_usage_log(
        self,
        tenant_id: int,
        model_name: str,
        request_summary: str,
        tokens_used: int,
        credits_used: int,
        success: bool = True,
    ) -> OcrUsageLog:
        log = OcrUsageLog(
            tenant_id=tenant_id,
            model_name=model_name,
            request_summary=request_summary,
            tokens_used=tokens_used,
            credits_used=credits_used,
            success=success,
        )
        self.session.add(log)
        await self.session.flush()
        return log


class NoSQLRepository(BaseRepository):
    def __init__(self) -> None:
        raise NotImplementedError("NoSQL repository is not implemented yet.")

    async def get_tenant_by_name(self, name: str) -> Optional[Tenant]:
        raise NotImplementedError

    async def get_active_api_key_by_hash(self, key_hash: str) -> Optional[ApiKey]:
        raise NotImplementedError

    async def create_tenant_with_api_key(
        self, name: str, key_name: str, key_hash: str, credits: int
    ) -> Tuple[Tenant, ApiKey]:
        raise NotImplementedError

    async def get_tenant_credits(self, tenant_id: int) -> Optional[int]:
        raise NotImplementedError

    async def count_usage_since(self, tenant_id: int, since: datetime) -> int:
        raise NotImplementedError

    async def deduct_credits(self, tenant_id: int, amount: int) -> bool:
        raise NotImplementedError

    async def add_usage_log(
        self,
        tenant_id: int,
        model_name: str,
        request_summary: str,
        tokens_used: int,
        credits_used: int,
        success: bool = True,
    ) -> OcrUsageLog:
        raise NotImplementedError


def get_repository(session: AsyncSession) -> BaseRepository:
    if settings.DATABASE_TYPE == DatabaseType.SQL:
        return SQLRepository(session)
    return NoSQLRepository()
