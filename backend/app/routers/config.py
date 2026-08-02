"""
Config Router — Runtime LLM provider configuration and model listing.

Includes automatic detection of locally installed Ollama models so the user
never hits a 404 model error.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import httpx
import logging

from app.config import get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/config", tags=["config"])


# ── Schemas ─────────────────────────────────────────────────────────

class LLMConfig(BaseModel):
    provider: str  # ollama | openai | anthropic | gemini
    model: Optional[str] = None
    api_key: Optional[str] = None  # for cloud provider (not persisted)


class LLMConfigOut(BaseModel):
    provider: str
    model: str
    ollama_base_url: str


class OllamaModel(BaseModel):
    name: str
    size: Optional[str] = None
    modified_at: Optional[str] = None


# ── Runtime State ───────────────────────────────────────────────────

_runtime_config = {
    "provider": None,
    "model": None,
    "api_key": None,
}


def get_installed_ollama_models() -> list[str]:
    """Fetch installed model names from local Ollama instance."""
    settings = get_settings()
    try:
        with httpx.Client(timeout=2.0) as client:
            resp = client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
            if resp.status_code == 200:
                data = resp.json()
                return [m.get("name") for m in data.get("models", []) if m.get("name")]
    except Exception:
        pass
    return []


# Default models per cloud provider
_CLOUD_DEFAULT_MODELS = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-sonnet-4-20250514",
    "gemini": "gemini-2.5-flash-lite",
}


def get_active_provider() -> str:
    """Get the currently active LLM provider."""
    if _runtime_config["provider"]:
        return _runtime_config["provider"]
    return get_settings().LLM_PROVIDER


def get_active_model() -> str:
    """Get the currently active model name, auto-detecting for Ollama."""
    provider = get_active_provider()
    settings = get_settings()

    if provider == "ollama":
        installed = get_installed_ollama_models()
        # If user/runtime selected a model and it's installed, use it
        if _runtime_config["model"] and installed and _runtime_config["model"] in installed:
            return _runtime_config["model"]
        # Otherwise, if any models are installed in Ollama, pick the first one
        if installed:
            return installed[0]
        # Fallback to configured setting
        return _runtime_config["model"] or settings.OLLAMA_MODEL

    elif provider == "openai":
        model = _runtime_config["model"]
        if not model or not model.startswith("gpt"):
            return settings.OPENAI_MODEL
        return model

    elif provider == "anthropic":
        model = _runtime_config["model"]
        if not model or not model.startswith("claude"):
            return settings.ANTHROPIC_MODEL
        return model

    elif provider == "gemini":
        model = _runtime_config["model"]
        if not model or not model.startswith("gemini"):
            return settings.GEMINI_MODEL
        return model

    return settings.OLLAMA_MODEL


def get_active_api_key() -> Optional[str]:
    """Get the currently active API key for the selected cloud provider."""
    if _runtime_config["api_key"]:
        return _runtime_config["api_key"]
    settings = get_settings()
    provider = get_active_provider()
    key_map = {
        "openai": settings.OPENAI_API_KEY,
        "anthropic": settings.ANTHROPIC_API_KEY,
        "gemini": settings.GEMINI_API_KEY,
    }
    return key_map.get(provider)


# ── Endpoints ───────────────────────────────────────────────────────

@router.get("", response_model=LLMConfigOut)
async def get_config():
    """Get current LLM configuration."""
    settings = get_settings()
    return LLMConfigOut(
        provider=get_active_provider(),
        model=get_active_model(),
        ollama_base_url=settings.OLLAMA_BASE_URL,
    )


@router.put("")
async def update_config(body: LLMConfig):
    """Update LLM provider and model at runtime."""
    valid_providers = ("ollama", "openai", "anthropic", "gemini")
    if body.provider not in valid_providers:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid provider: {body.provider}. Supported: {', '.join(valid_providers)}.",
        )

    _runtime_config["provider"] = body.provider

    if body.model:
        _runtime_config["model"] = body.model
    else:
        # Reset model to default for newly selected provider
        if body.provider == "ollama":
            installed = get_installed_ollama_models()
            _runtime_config["model"] = installed[0] if installed else get_settings().OLLAMA_MODEL
        elif body.provider in _CLOUD_DEFAULT_MODELS:
            _runtime_config["model"] = _CLOUD_DEFAULT_MODELS[body.provider]

    if body.api_key:
        _runtime_config["api_key"] = body.api_key

    active_model = get_active_model()
    logger.info(f"LLM Config updated: provider={body.provider}, model={active_model}")

    return {
        "status": "ok",
        "provider": body.provider,
        "model": active_model,
    }


@router.get("/models", response_model=list[OllamaModel])
async def list_ollama_models():
    """List available Ollama models by querying local Ollama API."""
    settings = get_settings()
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
            resp.raise_for_status()
            data = resp.json()
            models = []
            for m in data.get("models", []):
                size_bytes = m.get("size", 0)
                size_str = (
                    f"{size_bytes / 1e9:.1f}GB" if size_bytes > 1e6 else "unknown"
                )
                models.append(
                    OllamaModel(
                        name=m.get("name", "unknown"),
                        size=size_str,
                        modified_at=m.get("modified_at"),
                    )
                )
            return models
    except Exception as e:
        logger.warning(f"Could not list Ollama models: {e}")
        return []
