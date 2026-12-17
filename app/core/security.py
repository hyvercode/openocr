import hashlib
import secrets

from fastapi.security import HTTPBearer

bearer_scheme = HTTPBearer(auto_error=False)


def generate_api_key() -> str:
    return secrets.token_urlsafe(32)


def hash_api_key(api_key: str) -> str:
    return hashlib.sha256(api_key.strip().encode("utf-8")).hexdigest()
