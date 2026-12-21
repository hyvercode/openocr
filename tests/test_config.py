"""Config parsing for client-facing settings."""

from app.core.config import Settings


def test_cors_origins_empty_by_default():
    assert Settings().cors_origins == []


def test_cors_origins_parses_comma_list():
    s = Settings(CORS_ORIGINS="https://a.example, https://b.example ,,")
    assert s.cors_origins == ["https://a.example", "https://b.example"]
