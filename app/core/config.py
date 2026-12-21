from enum import Enum
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseType(str, Enum):
    SQL = "SQL"
    NOSQL = "NOSQL"


class AIProvider(str, Enum):
    OLLAMA = "ollama"
    OPENAI = "openai"


class Settings(BaseSettings):
    PROJECT_NAME: str = "OPEN OCR API"
    API_V1_PREFIX: str = "/v1"

    DATABASE_TYPE: DatabaseType = Field(default=DatabaseType.SQL)
    DATABASE_URL: str = Field(default="sqlite+aiosqlite:///./test.db")
    DB_ECHO: bool = Field(default=False)

    AI_PROVIDER: AIProvider = Field(default=AIProvider.OLLAMA)
    AI_MODEL: Optional[str] = Field(default=None)
    AI_TIMEOUT_SECONDS: Optional[float] = Field(default=None, gt=0)
    AI_MAX_CONCURRENCY: Optional[int] = Field(default=None, gt=0)
    AI_MAX_RETRIES: Optional[int] = Field(default=None, ge=0, le=5)

    OLLAMA_BASE_URL: str = Field(default="http://127.0.0.1:11434")
    OLLAMA_MODEL: str = Field(default="qwen3-vl:8b")
    OLLAMA_NUM_CTX: int = Field(default=32768, gt=0)
    OLLAMA_NUM_PREDICT: int = Field(default=16384, gt=0)
    OLLAMA_TIMEOUT_SECONDS: float = Field(default=1800.0, gt=0)
    OLLAMA_MAX_CONCURRENCY: int = Field(default=1, gt=0)
    OLLAMA_MAX_RETRIES: int = Field(default=2, ge=0, le=5)

    OPENAI_BASE_URL: str = Field(default="https://api.openai.com/v1")
    OPENAI_API_KEY: str = Field(default="")
    OPENAI_MODEL: str = Field(default="gpt-4o-mini")

    MAX_IMAGE_MB: float = Field(default=5.0, gt=0)
    MAX_IMAGE_PIXELS: int = Field(default=40_000_000, gt=0)
    MAX_DOCUMENT_MB: float = Field(default=10.0, gt=0)
    MAX_PDF_PAGES: int = Field(default=10, gt=0)
    PDF_RENDER_DPI: int = Field(default=150, ge=72, le=300)
    MAX_SPREADSHEET_ROWS: int = Field(default=500, gt=0)
    MAX_EXTRACTED_TEXT_CHARS: int = Field(default=20000, gt=0)
    MAX_FILES_PER_BATCH: int = Field(default=10, gt=0)
    RATE_LIMIT_PER_MINUTE: int = Field(default=10, gt=0)
    CREDITS_PER_REQUEST: int = Field(default=1, gt=0)
    DEFAULT_TENANT_CREDITS: int = Field(default=100, ge=0)

    ADMIN_API_KEY: str = Field(default="dev-admin-key-change-me")

    CORS_ORIGINS: str = Field(default="")

    @property
    def cors_origins(self) -> List[str]:
        return [
            origin.strip()
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def max_image_bytes(self) -> int:
        return int(self.MAX_IMAGE_MB * 1024 * 1024)

    @property
    def max_document_bytes(self) -> int:
        return int(self.MAX_DOCUMENT_MB * 1024 * 1024)

    @property
    def ai_model(self) -> str:
        if self.AI_MODEL:
            return self.AI_MODEL
        if self.AI_PROVIDER == AIProvider.OPENAI:
            return self.OPENAI_MODEL
        return self.OLLAMA_MODEL

    @property
    def ai_timeout_seconds(self) -> float:
        if self.AI_TIMEOUT_SECONDS is not None:
            return self.AI_TIMEOUT_SECONDS
        return self.OLLAMA_TIMEOUT_SECONDS

    @property
    def ai_max_concurrency(self) -> int:
        if self.AI_MAX_CONCURRENCY is not None:
            return self.AI_MAX_CONCURRENCY
        return self.OLLAMA_MAX_CONCURRENCY

    @property
    def ai_max_retries(self) -> int:
        if self.AI_MAX_RETRIES is not None:
            return self.AI_MAX_RETRIES
        return self.OLLAMA_MAX_RETRIES

    @field_validator("AI_PROVIDER", mode="before")
    @classmethod
    def _normalize_provider(cls, value: object) -> object:
        if isinstance(value, AIProvider):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower().replace("-", "_")
            aliases = {
                "ollama": AIProvider.OLLAMA,
                "openai": AIProvider.OPENAI,
                "openai_compatible": AIProvider.OPENAI,
                "openai_compat": AIProvider.OPENAI,
                "compatible": AIProvider.OPENAI,
            }
            if normalized in aliases:
                return aliases[normalized]
            raise ValueError("AI_PROVIDER must be 'ollama' or 'openai'")
        return value

    @field_validator("OLLAMA_BASE_URL", "OPENAI_BASE_URL")
    @classmethod
    def _strip_trailing_slash(cls, value: str) -> str:
        return value.rstrip("/")


settings = Settings()
