from enum import Enum

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseType(str, Enum):
    SQL = "SQL"
    NOSQL = "NOSQL"


class Settings(BaseSettings):
    PROJECT_NAME: str = "SaaS OCR API"
    API_V1_PREFIX: str = "/v1"

    DATABASE_TYPE: DatabaseType = Field(default=DatabaseType.SQL)
    DATABASE_URL: str = Field(default="sqlite+aiosqlite:///./test.db")
    DB_ECHO: bool = Field(default=False)

    OLLAMA_BASE_URL: str = Field(default="http://127.0.0.1:11434")
    OLLAMA_MODEL: str = Field(default="qwen3-vl-ocr:8b")
    OLLAMA_TIMEOUT_SECONDS: float = Field(default=60.0, gt=0)
    OLLAMA_MAX_CONCURRENCY: int = Field(default=4, gt=0)
    OLLAMA_MAX_RETRIES: int = Field(default=2, ge=0, le=5)

    MAX_IMAGE_MB: float = Field(default=5.0, gt=0)
    MAX_IMAGE_PIXELS: int = Field(default=40_000_000, gt=0)
    RATE_LIMIT_PER_MINUTE: int = Field(default=10, gt=0)
    CREDITS_PER_REQUEST: int = Field(default=1, gt=0)
    DEFAULT_TENANT_CREDITS: int = Field(default=100, ge=0)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def max_image_bytes(self) -> int:
        return int(self.MAX_IMAGE_MB * 1024 * 1024)

    @field_validator("OLLAMA_BASE_URL")
    @classmethod
    def _strip_trailing_slash(cls, value: str) -> str:
        return value.rstrip("/")


settings = Settings()
