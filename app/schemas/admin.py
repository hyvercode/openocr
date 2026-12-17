from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from app.core.config import settings


class TenantCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    credits: int = Field(
        default_factory=lambda: settings.DEFAULT_TENANT_CREDITS,
        ge=0,
        le=1_000_000_000,
    )
    key_name: str = Field(default="default", min_length=1, max_length=100)

    @field_validator("name", "key_name")
    @classmethod
    def _strip(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value


class TenantUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    credits: Optional[int] = Field(default=None, ge=0, le=1_000_000_000)
    credit_delta: Optional[int] = Field(
        default=None, ge=-1_000_000_000, le=1_000_000_000
    )
    is_active: Optional[bool] = None

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value

    @model_validator(mode="after")
    def _check_credit_fields(self) -> "TenantUpdateRequest":
        if self.credits is not None and self.credit_delta is not None:
            raise ValueError("Provide either credits or credit_delta, not both")
        return self


class ApiKeyCreateRequest(BaseModel):
    key_name: str = Field(..., min_length=1, max_length=100)

    @field_validator("key_name")
    @classmethod
    def _strip_key_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value


class ApiKeyUpdateRequest(BaseModel):
    is_active: bool
