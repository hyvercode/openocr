import asyncio
import secrets
import sys
import argparse
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text

from app.models.database import Base, Tenant, ApiKey
from app.core.config import settings
from app.core.security import hash_api_key

DATABASE_URL = settings.DATABASE_URL

# Create the engine and session factory
engine = create_async_engine(DATABASE_URL, echo=True)
AsyncSessionLocal = async_sessionmaker(bind=engine, expire_on_commit=False)

async def create_tenant():
    parser = argparse.ArgumentParser(description="Create a new tenant and an associated API key.")
    parser.add_argument("--name", required=True, help="The name of the tenant")
    parser.add_argument("--initial_credits", type=int, default=100, help="Initial credits for the tenant")
    args = parser.parse_args()

    async with AsyncSessionLocal() as session:
        async with session.begin():
            # Generate a secure random API key
            raw_api_key = secrets.token_urlsafe(32)
            hashed_key = hash_api_key(raw_api_key)

            # Create Tenant record
            new_tenant = Tenant(
                name=args.name,
                api_key_hash=hashed_key
            )
            session.add(new_tenant)
            await session.flush()  # Get the tenant ID

            # Create ApiKey record
            new_api_key = ApiKey(
                tenant_id=new_tenant.id,
                key_name=f"default_key_{args.name}",
                is_active=True
            )
            session.add(new_api_key)

            await session.commit()
            
            print(f"Successfully created tenant: {args.name}")
            print(f"API Key (Show this only once): {raw_api_key}")

if __name__ == "__main__":
    try:
        asyncio.run(create_tenant())
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
