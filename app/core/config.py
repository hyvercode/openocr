from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Optional
from enum import Enum

class DatabaseType(str, Enum):
    SQL = "SQL"
    NOSQL = "NOSQL"

class Settings(BaseSettings):
    DATABASE_TYPE: DatabaseType = Field(default=DatabaseType.SQL)
    DATABASE_URL: str = Field(default="sqlite+aiosqlite:///./test.db")
    OLLAMA_URL: str = Field(default="http://localhost:11434")
    OLLAMA_MODEL: str = Field(default="qwen3-vl-ocr:8b")
    OLLAMA_BASE_URL: str = Field(default="http://127.0.0.1:11434")
    SECRET_KEY: str = Field(default="super-secret-key-change-me-in-production")
    PROJECT_NAME: str = "Saas OCR API"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
