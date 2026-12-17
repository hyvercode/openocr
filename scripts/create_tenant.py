import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import settings
from app.core.security import generate_api_key, hash_api_key
from app.models.database import AsyncSessionLocal, Base, engine
from app.repositories import SQLRepository


async def create_tenant(name: str, key_name: str, credits: int) -> str:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    raw_api_key = generate_api_key()

    async with AsyncSessionLocal() as session:
        repo = SQLRepository(session)

        if await repo.get_tenant_by_name(name) is not None:
            raise ValueError(f"Tenant {name!r} already exists.")

        await repo.create_tenant_with_api_key(
            name=name,
            key_name=key_name,
            key_hash=hash_api_key(raw_api_key),
            credits=credits,
        )
        await session.commit()

    await engine.dispose()
    return raw_api_key


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create a new tenant and an associated API key."
    )
    parser.add_argument("--name", required=True, help="The name of the tenant")
    parser.add_argument(
        "--key-name",
        default="default",
        help="A label for the generated API key",
    )
    parser.add_argument(
        "--credits",
        type=int,
        default=settings.DEFAULT_TENANT_CREDITS,
        help="Initial credits for the tenant",
    )
    args = parser.parse_args()

    try:
        raw_api_key = asyncio.run(
            create_tenant(args.name, args.key_name, args.credits)
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Successfully created tenant: {args.name}")
    print(f"API Key (show this only once): {raw_api_key}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
