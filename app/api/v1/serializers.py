from datetime import datetime
from typing import Any, Dict, Optional

from app.models.database import ApiKey, Tenant


def iso(value: Optional[datetime]) -> Optional[str]:
    return value.isoformat() if value is not None else None


def tenant_to_dict(tenant: Tenant) -> Dict[str, Any]:
    return {
        "id": tenant.id,
        "name": tenant.name,
        "credits": tenant.credits,
        "is_active": tenant.is_active,
        "created_at": iso(tenant.created_at),
    }


def api_key_to_dict(api_key: ApiKey) -> Dict[str, Any]:
    return {
        "id": api_key.id,
        "tenant_id": api_key.tenant_id,
        "key_name": api_key.key_name,
        "is_active": api_key.is_active,
        "created_at": iso(api_key.created_at),
    }


def usage_to_dict(item: Dict[str, Any]) -> Dict[str, Any]:
    log = item["log"]
    return {
        "id": log.id,
        "tenant_id": log.tenant_id,
        "tenant_name": item.get("tenant_name"),
        "model_name": log.model_name,
        "request_summary": log.request_summary,
        "tokens_used": log.tokens_used,
        "credits_used": log.credits_used,
        "success": log.success,
        "created_at": iso(log.created_at),
    }


def tenant_stats_to_dict(item: Dict[str, Any]) -> Dict[str, Any]:
    data = tenant_to_dict(item["tenant"])
    data.update(
        {
            "requests": item["requests"],
            "tokens": item["tokens"],
            "credits_used": item["credits_used"],
            "last_used_at": iso(item.get("last_used_at")),
        }
    )
    return data
