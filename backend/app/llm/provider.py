"""
LLM Provider Abstraction Layer

Supports Ollama (local) and Google Gemini (cloud).
Each provider implements async streaming via the same interface.
"""

import json
import logging
from abc import ABC, abstractmethod
from typing import AsyncGenerator, Optional

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)


# ── Abstract Base ───────────────────────────────────────────────────

class LLMProvider(ABC):
    """Base class for all LLM providers."""

    @abstractmethod
    async def stream(
        self,
        messages: list[dict],
        system_prompt: str = "",
    ) -> AsyncGenerator[str, None]:
        """Stream text tokens from the LLM."""
        ...

    @abstractmethod
    async def is_available(self) -> bool:
        """Check if the provider is reachable."""
        ...


# ── Ollama (Local) ──────────────────────────────────────────────────

class OllamaProvider(LLMProvider):
    """Local Ollama LLM provider using the /api/chat endpoint."""

    def __init__(self, base_url: str, model: str):
        self.base_url = base_url.rstrip("/")
        self.model = model

    async def stream(
        self,
        messages: list[dict],
        system_prompt: str = "",
    ) -> AsyncGenerator[str, None]:
        all_messages = []
        if system_prompt:
            all_messages.append({"role": "system", "content": system_prompt})
        all_messages.extend(messages)

        payload = {
            "model": self.model,
            "messages": all_messages,
            "stream": True,
            "options": {
                "temperature": 0.2,
                "top_p": 0.95,
            },
        }

        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(120.0)) as client:
                async with client.stream(
                    "POST",
                    f"{self.base_url}/api/chat",
                    json=payload,
                ) as resp:
                    if resp.status_code == 404:
                        yield f"⚠️ Model '{self.model}' was not found in your local Ollama instance.\n\nTo fix this:\n- Select an installed model (like `llama3.2:3b`) from the bottom-left dropdown\n- Or pull it in your terminal: `ollama pull {self.model}`"
                        return
                    resp.raise_for_status()
                    async for line in resp.aiter_lines():
                        if not line.strip():
                            continue
                        try:
                            data = json.loads(line)
                            content = data.get("message", {}).get("content", "")
                            if content:
                                yield content
                            if data.get("done", False):
                                break
                        except json.JSONDecodeError:
                            continue
        except httpx.ConnectError:
            yield f"⚠️ Could not connect to local Ollama server at `{self.base_url}`.\n\nPlease make sure Ollama is running (`ollama serve`)."
        except Exception as e:
            logger.error(f"Ollama streaming error: {e}")
            yield f"⚠️ Ollama error: {str(e)}"

    async def is_available(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                return resp.status_code == 200
        except Exception:
            return False


# ── Google Gemini (Cloud) ───────────────────────────────────────────

class GeminiProvider(LLMProvider):
    """Google Gemini provider using official google.genai SDK."""

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash-lite"):
        self.api_key = api_key
        self.model = model

    async def stream(
        self,
        messages: list[dict],
        system_prompt: str = "",
    ) -> AsyncGenerator[str, None]:
        try:
            from google import genai
            from google.genai import types
            import asyncio

            client = genai.Client(api_key=self.api_key)

            # Format messages for Gemini
            contents = []
            for msg in messages:
                role = "user" if msg["role"] == "user" else "model"
                contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])]))

            config = types.GenerateContentConfig(
                system_instruction=system_prompt if system_prompt else None,
            )

            # Try requested model, with fallback to gemini-flash-latest / gemini-flash-lite-latest for free tier
            model_options = [self.model, "gemini-2.5-flash-lite", "gemini-flash-latest", "gemini-flash-lite-latest"]
            last_err = None

            for m in model_options:
                try:
                    response_stream = await asyncio.to_thread(
                        client.models.generate_content_stream,
                        model=m,
                        contents=contents,
                        config=config,
                    )
                    for chunk in response_stream:
                        if chunk.text:
                            yield chunk.text
                    return  # Success
                except Exception as e:
                    last_err = e
                    if "404" in str(e) or "NOT_FOUND" in str(e):
                        continue  # Try next free model option
                    else:
                        raise e

            if last_err:
                raise last_err

        except ImportError:
            yield "⚠️ Error: google-genai package not installed. Run: pip install google-genai"
        except Exception as e:
            err_str = str(e)
            logger.error(f"Gemini error: {err_str}")
            if "API_KEY_INVALID" in err_str or "400" in err_str or "invalid" in err_str.lower():
                yield "⚠️ Invalid Gemini API Key (400).\n\nPlease enter a valid Google Gemini API key in the bottom-left settings toggle."
            elif "429" in err_str or "RESOURCE_EXHAUSTED" in err_str or "ResourceExhausted" in err_str:
                yield "⚠️ Gemini Free Tier Rate Limit / Quota Reached (429).\n\nPlease wait 30-60 seconds for the free tier per-minute quota to reset, or check your Google AI Studio quota."
            else:
                yield f"⚠️ Error communicating with Google Gemini: {err_str}"

    async def is_available(self) -> bool:
        return bool(self.api_key)


# ── OpenAI (Cloud) ──────────────────────────────────────────────────

class OpenAIProvider(LLMProvider):
    """OpenAI provider using the official openai SDK with async streaming."""

    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        self.api_key = api_key
        self.model = model

    async def stream(
        self,
        messages: list[dict],
        system_prompt: str = "",
    ) -> AsyncGenerator[str, None]:
        try:
            from openai import AsyncOpenAI

            client = AsyncOpenAI(api_key=self.api_key)

            all_messages = []
            if system_prompt:
                all_messages.append({"role": "system", "content": system_prompt})
            all_messages.extend(messages)

            response = await client.chat.completions.create(
                model=self.model,
                messages=all_messages,
                stream=True,
                temperature=0.2,
                top_p=0.95,
            )

            async for chunk in response:
                delta = chunk.choices[0].delta if chunk.choices else None
                if delta and delta.content:
                    yield delta.content

        except ImportError:
            yield "⚠️ Error: openai package not installed. Run: pip install openai"
        except Exception as e:
            err_str = str(e)
            logger.error(f"OpenAI error: {err_str}")
            if "invalid_api_key" in err_str.lower() or "401" in err_str:
                yield "⚠️ Invalid OpenAI API Key. Please enter a valid key in the bottom-left settings toggle."
            elif "429" in err_str or "rate_limit" in err_str.lower():
                yield "⚠️ OpenAI Rate Limit reached. Please wait a moment and try again."
            elif "model_not_found" in err_str.lower() or "404" in err_str:
                yield f"⚠️ OpenAI model '{self.model}' not found. Please select a different model."
            else:
                yield f"⚠️ Error communicating with OpenAI: {err_str}"

    async def is_available(self) -> bool:
        return bool(self.api_key)


# ── Anthropic (Cloud) ───────────────────────────────────────────────

class AnthropicProvider(LLMProvider):
    """Anthropic Claude provider using the official anthropic SDK with async streaming."""

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514"):
        self.api_key = api_key
        self.model = model

    async def stream(
        self,
        messages: list[dict],
        system_prompt: str = "",
    ) -> AsyncGenerator[str, None]:
        try:
            from anthropic import AsyncAnthropic

            client = AsyncAnthropic(api_key=self.api_key)

            # Anthropic requires messages to alternate user/assistant; filter out system
            filtered_messages = [
                m for m in messages if m["role"] in ("user", "assistant")
            ]

            async with client.messages.stream(
                model=self.model,
                max_tokens=4096,
                system=system_prompt if system_prompt else "",
                messages=filtered_messages,
            ) as stream:
                async for text in stream.text_stream:
                    yield text

        except ImportError:
            yield "⚠️ Error: anthropic package not installed. Run: pip install anthropic"
        except Exception as e:
            err_str = str(e)
            logger.error(f"Anthropic error: {err_str}")
            if "authentication_error" in err_str.lower() or "401" in err_str:
                yield "⚠️ Invalid Anthropic API Key. Please enter a valid key in the bottom-left settings toggle."
            elif "429" in err_str or "rate_limit" in err_str.lower():
                yield "⚠️ Anthropic Rate Limit reached. Please wait a moment and try again."
            elif "not_found" in err_str.lower() or "404" in err_str:
                yield f"⚠️ Anthropic model '{self.model}' not found. Please select a different model."
            else:
                yield f"⚠️ Error communicating with Anthropic: {err_str}"

    async def is_available(self) -> bool:
        return bool(self.api_key)


# ── Factory ─────────────────────────────────────────────────────────

def get_llm_provider(
    provider: Optional[str] = None,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
) -> LLMProvider:
    """
    Factory function to create the appropriate LLM provider.
    Supports: ollama, openai, anthropic, gemini.
    Falls back to settings if no explicit values given.
    """
    from app.routers.config import (
        get_active_provider,
        get_active_model,
        get_active_api_key,
    )

    provider = provider or get_active_provider()
    model = model or get_active_model()
    api_key = api_key or get_active_api_key()
    settings = get_settings()

    if provider == "ollama":
        return OllamaProvider(
            base_url=settings.OLLAMA_BASE_URL,
            model=model or settings.OLLAMA_MODEL,
        )
    elif provider == "openai":
        if not api_key:
            raise ValueError("OpenAI API key is required. Set OPENAI_API_KEY or provide via UI.")
        return OpenAIProvider(api_key=api_key, model=model or settings.OPENAI_MODEL)
    elif provider == "anthropic":
        if not api_key:
            raise ValueError("Anthropic API key is required. Set ANTHROPIC_API_KEY or provide via UI.")
        return AnthropicProvider(api_key=api_key, model=model or settings.ANTHROPIC_MODEL)
    elif provider == "gemini":
        if not api_key:
            raise ValueError("Gemini API key is required. Set GEMINI_API_KEY or provide via UI.")
        return GeminiProvider(api_key=api_key, model=model or settings.GEMINI_MODEL)
    else:
        raise ValueError(
            f"Unknown LLM provider: '{provider}'. "
            "Supported providers: 'ollama', 'openai', 'anthropic', 'gemini'."
        )
