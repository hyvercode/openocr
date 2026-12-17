from typing import List, Optional, Any
from abc import ABC, abstractmethod
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.sql import func
from sqlalchemy.orm import selectinload
from sqlalchemy import select
from app.models.database import Tenant, ApiKey, OcrUsageLog
from app.core.config import settings

class BaseRepository(ABC):
    @abstractmethod
    async def get_tenant_by_name(self, name: str) -> Optional[Tenant]:
        pass

    @abstractmethod
    async def create_tenant(self, name: str, api_key_hash: str) -> Tenant:
        pass

    @abstractmethod
    async def get_api_key(self, key_name: str) -> Optional[ApiKey]:
        pass

    @abstractmethod
    async def log_usage(self, tenant_id: int, model_name: str, prompt: str, tokens_used: int) -> OcrUsageLog:
        pass

class SQLRepository(BaseRepository):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_tenant_by_name(self, name: str) -> Optional[Tenant]:
        result = await self.session.execute(select(Tenant).where(Tenant.name == name))
        return result.scalars().first()

    async def create_tenant(self, name: str, api_key_hash: str) -> Tenant:
        new_tenant = Tenant(name=name, api_key_hash=api_key_hash)
        self.session.add(new_tenant)
        await self.session.commit()
        return new_tenant

    async def get_api_key(self, key_name: str) -> Optional[ApiKey]:
        result = await self.session.execute(select(ApiKey).where(ApiKey.key_name == key_name))
        return result.scalars().first()

    async def log_usage(self, tenant_id: int, model_name: str, prompt: str, tokens_used: int) -> OcrUsageLog:
        log = OcrUsageLog(tenant_id=tenant_id, model_name=model_name, prompt=prompt, tokens_used=tokens_used)
        self.session.add(log)
        await self.session.commit()
        return log

class NoSQLRepository(BaseRepository):
    # Placeholder for MongoDB/NoSQL implementation
    def __init__(self):
        pass

    async def get_tenant_by_name(self, name: str) -> Optional[Tenant]:
        # Implement NoSQL logic here
        return None

    async def create_tenant(self, name: str, api_key_hash: str) -> Tenant:
        # Implement NoSQL logic here
        pass

    async def get_api_key(self, key_name: str) -> Optional[ApiKey]:
        # Implement NoSQL logic here
        return None

    async def log_usage(self, tenant_id: int, model_name: str, prompt: str, tokens_used: int) -> OcrUsageLog:
        # Implement NoSQL logic here
        pass

def get_repository(session: AsyncSession) -> BaseRepository:
    if settings.DATABASE_TYPE == "SQL":
        return SQLRepository(session)
    else:
        return NoSQLRepository()
