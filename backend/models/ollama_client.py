"""
Ollama API client — handles all communication with the local Ollama server.
Optimized for low-resource environment with caching and short prompts.
"""

import json
import time
import hashlib
from functools import lru_cache
from typing import Any, Optional

import httpx
import structlog

from backend.config import OLLAMA_HOST, OLLAMA_MODEL, MODEL_TEMPERATURE, MODEL_MAX_TOKENS

logger = structlog.get_logger(__name__)


class OllamaClient:
    """Wrapper around Ollama REST API for structured tool-call generation."""

    def __init__(self):
        self.base_url = OLLAMA_HOST
        self.model = OLLAMA_MODEL
        self.client = httpx.AsyncClient(timeout=120.0)
        self._response_cache: dict[str, dict] = {}
        self._cache_max_size = 100

    async def check_connection(self) -> bool:
        """Verify Ollama is running and the model is available."""
        try:
            resp = await self.client.get(f"{self.base_url}/api/tags")
            if resp.status_code == 200:
                models = resp.json().get("models", [])
                model_names = [m["name"] for m in models]
                if any(self.model in name for name in model_names):
                    logger.info("ollama_connected", model=self.model)
                    return True
                logger.warning("model_not_found", model=self.model, available=model_names)
                return False
        except Exception as e:
            logger.error("ollama_connection_failed", error=str(e))
            return False

    def _cache_key(self, prompt: str, system: str) -> str:
        """Generate cache key for repeated queries."""
        content = f"{system}:{prompt}"
        return hashlib.md5(content.encode()).hexdigest()

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        format_json: bool = True,
    ) -> dict[str, Any]:
        """
        Generate a response from Ollama.
        Returns parsed JSON if format_json=True, else raw text in a dict.
        """
        # Check cache
        cache_key = self._cache_key(prompt, system_prompt)
        if cache_key in self._response_cache:
            logger.info("cache_hit", key=cache_key[:8])
            return self._response_cache[cache_key]

        payload = {
            "model": self.model,
            "prompt": prompt,
            "system": system_prompt,
            "stream": False,
            "options": {
                "temperature": MODEL_TEMPERATURE,
                "num_predict": MODEL_MAX_TOKENS,
                "top_p": 0.9,
                "repeat_penalty": 1.1,
            },
        }

        if format_json:
            payload["format"] = "json"

        start = time.time()
        try:
            resp = await self.client.post(
                f"{self.base_url}/api/generate",
                json=payload,
            )
            resp.raise_for_status()
            raw = resp.json()
            elapsed_ms = (time.time() - start) * 1000

            response_text = raw.get("response", "")
            logger.info(
                "ollama_response",
                model=self.model,
                elapsed_ms=round(elapsed_ms, 1),
                tokens=raw.get("eval_count", 0),
            )

            if format_json:
                try:
                    parsed = json.loads(response_text)
                except json.JSONDecodeError:
                    # Try to extract JSON from the response
                    parsed = self._extract_json(response_text)

                # Cache successful responses
                if len(self._response_cache) < self._cache_max_size:
                    self._response_cache[cache_key] = parsed
                return parsed
            else:
                result = {"text": response_text}
                return result

        except httpx.HTTPStatusError as e:
            logger.error("ollama_http_error", status=e.response.status_code)
            raise
        except Exception as e:
            logger.error("ollama_error", error=str(e))
            raise

    async def chat(
        self,
        messages: list[dict[str, str]],
        format_json: bool = True,
    ) -> dict[str, Any]:
        """
        Chat completion using Ollama's chat endpoint.
        Messages format: [{"role": "system"|"user"|"assistant", "content": "..."}]
        """
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": MODEL_TEMPERATURE,
                "num_predict": MODEL_MAX_TOKENS,
                "top_p": 0.9,
                "repeat_penalty": 1.1,
            },
        }

        if format_json:
            payload["format"] = "json"

        start = time.time()
        try:
            resp = await self.client.post(
                f"{self.base_url}/api/chat",
                json=payload,
            )
            resp.raise_for_status()
            raw = resp.json()
            elapsed_ms = (time.time() - start) * 1000

            response_text = raw.get("message", {}).get("content", "")
            logger.info(
                "ollama_chat_response",
                model=self.model,
                elapsed_ms=round(elapsed_ms, 1),
            )

            if format_json:
                try:
                    return json.loads(response_text)
                except json.JSONDecodeError:
                    return self._extract_json(response_text)
            else:
                return {"text": response_text}

        except Exception as e:
            logger.error("ollama_chat_error", error=str(e))
            raise

    @staticmethod
    def _extract_json(text: str) -> dict:
        """Attempt to extract JSON from a text response that may contain extra content."""
        # Try to find JSON object in the text
        start_idx = text.find("{")
        end_idx = text.rfind("}") + 1
        if start_idx != -1 and end_idx > start_idx:
            try:
                return json.loads(text[start_idx:end_idx])
            except json.JSONDecodeError:
                pass

        # Fallback: return as text response
        return {"text": text, "parse_error": True}

    async def close(self):
        """Clean up HTTP client."""
        await self.client.aclose()


# Singleton instance
ollama_client = OllamaClient()
