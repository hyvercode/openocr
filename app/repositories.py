from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import DatabaseType, settings
from app.models.database import ApiKey, OcrUsageLog, Tenant


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class BaseRepository(ABC):
    @abstractmethod
    async def get_tenant_by_name(self, name: str) -> Optional[Tenant]:
        ...

    @abstractmethod
    async def get_tenant_by_id(self, tenant_id: int) -> Optional[Tenant]:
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

    @abstractmethod
    async def list_tenants_with_stats(self) -> List[Dict[str, Any]]:
        ...

    @abstractmethod
    async def create_api_key(
        self, tenant_id: int, key_name: str, key_hash: str
    ) -> ApiKey:
        ...

    @abstractmethod
    async def list_api_keys(self, tenant_id: int) -> List[ApiKey]:
        ...

    @abstractmethod
    async def get_api_key_by_id(self, key_id: int) -> Optional[ApiKey]:
        ...

    @abstractmethod
    async def set_api_key_active(
        self, key_id: int, is_active: bool
    ) -> Optional[ApiKey]:
        ...

    @abstractmethod
    async def update_tenant(
        self,
        tenant_id: int,
        *,
        name: Optional[str] = None,
        credits: Optional[int] = None,
        is_active: Optional[bool] = None,
    ) -> Optional[Tenant]:
        ...

    @abstractmethod
    async def adjust_credits(self, tenant_id: int, delta: int) -> Optional[int]:
        ...

    @abstractmethod
    async def list_usage(
        self,
        tenant_id: Optional[int] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        ...

    @abstractmethod
    async def get_tenant_usage_summary(self, tenant_id: int) -> Dict[str, int]:
        ...

    @abstractmethod
    async def get_global_stats(self) -> Dict[str, int]:
        ...


class SQLRepository(BaseRepository):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_tenant_by_name(self, name: str) -> Optional[Tenant]:
        result = await self.session.execute(select(Tenant).where(Tenant.name == name))
        return result.scalars().first()

    async def get_tenant_by_id(self, tenant_id: int) -> Optional[Tenant]:
        return await self.session.get(Tenant, tenant_id)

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

    async def list_tenants_with_stats(self) -> List[Dict[str, Any]]:
        usage_stats = (
            select(
                OcrUsageLog.tenant_id.label("tenant_id"),
                func.count(OcrUsageLog.id).label("requests"),
                func.coalesce(func.sum(OcrUsageLog.tokens_used), 0).label("tokens"),
                func.coalesce(func.sum(OcrUsageLog.credits_used), 0).label(
                    "credits_used"
                ),
                func.max(OcrUsageLog.created_at).label("last_used_at"),
            )
            .group_by(OcrUsageLog.tenant_id)
            .subquery()
        )
        stmt = (
            select(
                Tenant,
                func.coalesce(usage_stats.c.requests, 0),
                func.coalesce(usage_stats.c.tokens, 0),
                func.coalesce(usage_stats.c.credits_used, 0),
                usage_stats.c.last_used_at,
            )
            .outerjoin(usage_stats, Tenant.id == usage_stats.c.tenant_id)
            .order_by(Tenant.created_at.desc(), Tenant.id.desc())
        )
        rows = (await self.session.execute(stmt)).all()
        return [
            {
                "tenant": tenant,
                "requests": int(requests or 0),
                "tokens": int(tokens or 0),
                "credits_used": int(credits_used or 0),
                "last_used_at": last_used_at,
            }
            for tenant, requests, tokens, credits_used, last_used_at in rows
        ]

    async def create_api_key(
        self, tenant_id: int, key_name: str, key_hash: str
    ) -> ApiKey:
        api_key = ApiKey(tenant_id=tenant_id, key_name=key_name, key_hash=key_hash)
        self.session.add(api_key)
        await self.session.flush()
        return api_key

    async def list_api_keys(self, tenant_id: int) -> List[ApiKey]:
        stmt = (
            select(ApiKey)
            .where(ApiKey.tenant_id == tenant_id)
            .order_by(ApiKey.created_at.desc(), ApiKey.id.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_api_key_by_id(self, key_id: int) -> Optional[ApiKey]:
        return await self.session.get(ApiKey, key_id)

    async def set_api_key_active(
        self, key_id: int, is_active: bool
    ) -> Optional[ApiKey]:
        api_key = await self.get_api_key_by_id(key_id)
        if api_key is None:
            return None
        api_key.is_active = is_active
        await self.session.flush()
        return api_key

    async def update_tenant(
        self,
        tenant_id: int,
        *,
        name: Optional[str] = None,
        credits: Optional[int] = None,
        is_active: Optional[bool] = None,
    ) -> Optional[Tenant]:
        tenant = await self.get_tenant_by_id(tenant_id)
        if tenant is None:
            return None
        if name is not None:
            tenant.name = name
        if credits is not None:
            tenant.credits = credits
        if is_active is not None:
            tenant.is_active = is_active
        await self.session.flush()
        return tenant

    async def adjust_credits(self, tenant_id: int, delta: int) -> Optional[int]:
        stmt = (
            update(Tenant)
            .where(
                Tenant.id == tenant_id,
                Tenant.credits + delta >= 0,
            )
            .values(credits=Tenant.credits + delta)
        )
        result = await self.session.execute(stmt)
        if result.rowcount != 1:
            return None
        return await self.get_tenant_credits(tenant_id)

    async def list_usage(
        self,
        tenant_id: Optional[int] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        stmt = select(OcrUsageLog, Tenant.name).join(
            Tenant, Tenant.id == OcrUsageLog.tenant_id
        )
        if tenant_id is not None:
            stmt = stmt.where(OcrUsageLog.tenant_id == tenant_id)
        stmt = stmt.order_by(
            OcrUsageLog.created_at.desc(), OcrUsageLog.id.desc()
        ).limit(limit)
        rows = (await self.session.execute(stmt)).all()
        return [
            {"log": log, "tenant_name": tenant_name}
            for log, tenant_name in rows
        ]

    async def get_tenant_usage_summary(self, tenant_id: int) -> Dict[str, int]:
        stmt = select(
            func.count(OcrUsageLog.id),
            func.coalesce(func.sum(OcrUsageLog.tokens_used), 0),
            func.coalesce(func.sum(OcrUsageLog.credits_used), 0),
        ).where(OcrUsageLog.tenant_id == tenant_id)
        requests, tokens, credits = (await self.session.execute(stmt)).one()
        return {
            "requests": int(requests or 0),
            "tokens": int(tokens or 0),
            "credits_used": int(credits or 0),
        }

    async def get_global_stats(self) -> Dict[str, int]:
        since = _utcnow_naive() - timedelta(hours=24)

        total_tenants = await self.session.scalar(
            select(func.count()).select_from(Tenant)
        )
        active_tenants = await self.session.scalar(
            select(func.count()).select_from(Tenant).where(Tenant.is_active.is_(True))
        )
        total_credits = await self.session.scalar(
            select(func.coalesce(func.sum(Tenant.credits), 0))
        )
        total_requests = await self.session.scalar(
            select(func.count()).select_from(OcrUsageLog)
        )
        total_tokens = await self.session.scalar(
            select(func.coalesce(func.sum(OcrUsageLog.tokens_used), 0))
        )
        requests_24h = await self.session.scalar(
            select(func.count())
            .select_from(OcrUsageLog)
            .where(OcrUsageLog.created_at >= since)
        )

        return {
            "total_tenants": int(total_tenants or 0),
            "active_tenants": int(active_tenants or 0),
            "total_credits": int(total_credits or 0),
            "total_requests": int(total_requests or 0),
            "total_tokens": int(total_tokens or 0),
            "requests_24h": int(requests_24h or 0),
        }


class NoSQLRepository(BaseRepository):
    def __init__(self) -> None:
        raise NotImplementedError("NoSQL repository is not implemented yet.")

    async def get_tenant_by_name(self, name: str) -> Optional[Tenant]:
        raise NotImplementedError

    async def get_tenant_by_id(self, tenant_id: int) -> Optional[Tenant]:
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

    async def list_tenants_with_stats(self) -> List[Dict[str, Any]]:
        raise NotImplementedError

    async def create_api_key(
        self, tenant_id: int, key_name: str, key_hash: str
    ) -> ApiKey:
        raise NotImplementedError

    async def list_api_keys(self, tenant_id: int) -> List[ApiKey]:
        raise NotImplementedError

    async def get_api_key_by_id(self, key_id: int) -> Optional[ApiKey]:
        raise NotImplementedError

    async def set_api_key_active(
        self, key_id: int, is_active: bool
    ) -> Optional[ApiKey]:
        raise NotImplementedError

    async def update_tenant(
        self,
        tenant_id: int,
        *,
        name: Optional[str] = None,
        credits: Optional[int] = None,
        is_active: Optional[bool] = None,
    ) -> Optional[Tenant]:
        raise NotImplementedError

    async def adjust_credits(self, tenant_id: int, delta: int) -> Optional[int]:
        raise NotImplementedError

    async def list_usage(
        self,
        tenant_id: Optional[int] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        raise NotImplementedError

    async def get_tenant_usage_summary(self, tenant_id: int) -> Dict[str, int]:
        raise NotImplementedError

    async def get_global_stats(self) -> Dict[str, int]:
        raise NotImplementedError


def get_repository(session: AsyncSession) -> BaseRepository:
    if settings.DATABASE_TYPE == DatabaseType.SQL:
        return SQLRepository(session)
    return NoSQLRepository()
