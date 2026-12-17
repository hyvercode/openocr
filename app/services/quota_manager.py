from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from sqlalchemy import text
from typing import Optional
from app.models.database import Tenant, ApiKey, OcrUsageLog
from fastapi import HTTPException, status
from datetime import datetime, timedelta

class QuotaManager:
    @staticmethod
    async def check_quota(session: AsyncSession, tenant_id: int) -> bool:
        """
        Checks if the tenant has sufficient credits and is within rate limits.
        Implements a sliding window for 10 requests per minute.
        """
        # Rate limit check (10 requests per minute)
        one_minute_ago = datetime.utcnow() - timedelta(minutes=1)
        result = await session.execute(
            select(OcrUsageLog)
            .where(OcrUsageLog.tenant_id == tenant_id)
            .where(OcrUsageLog.created_at >= one_minute_ago)
        )
        count = len(result.scalars().all())
        
        if count >= 10:
            return False
            
        # Quota check (Placeholder for actual credit balance)
        # This would query a 'credits' column on the Tenant model
        return True

    @staticmethod
    async def log_usage(session: AsyncSession, tenant_id: int, model_name: str, prompt: str, tokens_used: int):
        """Logs the usage of the OCR model."""
        usage = OcrUsageLog(
            tenant_id=tenant_id,
            model_name=model_name,
            prompt=prompt,
            tokens_used=tokens_used
        )
        session.add(usage)
        await session.commit()

