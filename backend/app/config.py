"""
Lenny Growth Assistant — Application Configuration

Centralizes all environment variables and settings using pydantic-settings.
Supports SQLite (default) and PostgreSQL via DATABASE_URL toggle.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── LLM Configuration ──────────────────────────────────────────
    LLM_PROVIDER: str = "ollama"  # ollama | openai | anthropic | gemini
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2:3b"

    # ── Cloud LLM Keys ─────────────────────────────────────────────
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o-mini"

    ANTHROPIC_API_KEY: Optional[str] = None
    ANTHROPIC_MODEL: str = "claude-sonnet-4-20250514"

    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-2.5-flash-lite"

    # ── Database ───────────────────────────────────────────────────
    DATABASE_URL: str = "sqlite+aiosqlite:///./lenny.db"

    # ── ChromaDB ───────────────────────────────────────────────────
    CHROMA_PERSIST_DIR: str = "./chroma_data"
    MAX_EPISODES_TO_INGEST: Optional[int] = 30

    # ── Server ─────────────────────────────────────────────────────
    BACKEND_PORT: int = 8000
    FRONTEND_PORT: int = 5173


@lru_cache()
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
