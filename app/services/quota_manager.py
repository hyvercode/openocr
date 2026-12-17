from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.repositories import get_repository


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class QuotaManager:
    @staticmethod
    async def enforce(session: AsyncSession, tenant_id: int) -> None:
        repo = get_repository(session)

        since = _utcnow_naive() - timedelta(minutes=1)
        recent_requests = await repo.count_usage_since(tenant_id, since)
        if recent_requests >= settings.RATE_LIMIT_PER_MINUTE:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Try again later.",
            )

        credits = await repo.get_tenant_credits(tenant_id)
        if credits is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tenant not found",
            )
        if credits < settings.CREDITS_PER_REQUEST:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail="Insufficient credits",
            )

    @staticmethod
    async def record_usage(
        session: AsyncSession,
        tenant_id: int,
        model_name: str,
        request_summary: str,
        tokens_used: int,
        success: bool = True,
    ) -> None:
        repo = get_repository(session)
        cost = settings.CREDITS_PER_REQUEST if success else 0

        if cost:
            deducted = await repo.deduct_credits(tenant_id, cost)
            if not deducted:
                await session.rollback()
                raise HTTPException(
                    status_code=status.HTTP_402_PAYMENT_REQUIRED,
                    detail="Insufficient credits",
                )

        await repo.add_usage_log(
            tenant_id=tenant_id,
            model_name=model_name,
            request_summary=request_summary[:2048],
            tokens_used=tokens_used,
            credits_used=cost,
            success=success,
        )
        await session.commit()
