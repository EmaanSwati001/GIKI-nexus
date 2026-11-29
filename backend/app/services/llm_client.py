"""
Unified LLM Client for GIKI Nexus AI Academic Assistant (Milestone 3).
Supports Google Gemini (Google AI Studio REST API) and Groq (OpenAI-compatible / Groq SDK),
with automatic model fallback and safe error handling that never leaks API keys.
"""

import logging
from dataclasses import dataclass
from typing import Optional, List
import httpx

from backend.app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class LLMResult:
    text: str
    provider: str
    model: str
    mode: str  # "gemini" | "groq"


class UnifiedLLMClient:
    """Thin resilient wrapper over Gemini REST API and Groq SDK."""

    GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self):
        self.provider = (settings.LLM_PROVIDER or "gemini").lower()
        self.gemini_api_key = (settings.GEMINI_API_KEY or "").strip()
        self.gemini_model = (settings.GEMINI_MODEL or "gemini-flash-lite-latest").strip()
        self.groq_api_key = (settings.GROQ_API_KEY or "").strip()
        self.groq_orchestrator_model = settings.GROQ_ORCHESTRATOR_MODEL
        self.groq_synthesis_model = settings.GROQ_SYNTHESIS_MODEL

    def status(self) -> dict:
        """Return non-secret configuration status."""
        active_provider = self._resolve_provider()
        return {
            "configured_provider": self.provider,
            "active_provider": active_provider,
            "gemini_configured": bool(self.gemini_api_key),
            "gemini_model": self.gemini_model,
            "groq_configured": bool(self.groq_api_key),
            "groq_orchestrator_model": self.groq_orchestrator_model,
            "groq_synthesis_model": self.groq_synthesis_model,
        }

    def _resolve_provider(self) -> Optional[str]:
        if self.provider == "groq" and self.groq_api_key:
            return "groq"
        if self.provider == "gemini" and self.gemini_api_key:
            return "gemini"
        if self.gemini_api_key:
            return "gemini"
        if self.groq_api_key:
            return "groq"
        return None

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        role: str = "synthesis",
        temperature: float = 0.2,
        max_tokens: int = 1200,
    ) -> Optional[LLMResult]:
        """
        Generate text from the configured LLM provider.
        Returns None cleanly if no API key is configured or if all remote calls fail
        (allowing the assistant to fall back to deterministic grounded synthesis).
        """
        active = self._resolve_provider()
        if not active:
            return None

        if active == "groq":
            res = self._call_groq(system_prompt, user_prompt, role, temperature, max_tokens)
            if res:
                return res
            if self.gemini_api_key:
                return self._call_gemini(system_prompt, user_prompt, temperature, max_tokens)
            return None

        res = self._call_gemini(system_prompt, user_prompt, temperature, max_tokens)
        if res:
            return res
        if self.groq_api_key:
            return self._call_groq(system_prompt, user_prompt, role, temperature, max_tokens)
        return None

    def _call_gemini(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> Optional[LLMResult]:
        if not self.gemini_api_key:
            return None

        candidates: List[str] = []
        for m in [self.gemini_model, "gemini-flash-lite-latest", "gemini-flash-latest", "gemma-4-26b-a4b-it"]:
            if m and m not in candidates:
                candidates.append(m)

        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.gemini_api_key,
        }

        for model in candidates:
            url = f"{self.GEMINI_BASE}/{model}:generateContent"
            try:
                with httpx.Client(timeout=20.0) as client:
                    resp = client.post(url, json=payload, headers=headers)
                if resp.status_code == 200:
                    data = resp.json()
                    parts = (
                        data.get("candidates", [{}])[0]
                        .get("content", {})
                        .get("parts", [])
                    )
                    text = "".join(p.get("text", "") for p in parts).strip()
                    if text:
                        return LLMResult(text=text, provider="gemini", model=model, mode="gemini")
                else:
                    logger.warning("Gemini model %s returned HTTP %s", model, resp.status_code)
            except Exception as exc:
                logger.warning("Gemini request failed on %s: %s", model, type(exc).__name__)
        return None

    def _call_groq(
        self,
        system_prompt: str,
        user_prompt: str,
        role: str,
        temperature: float,
        max_tokens: int,
    ) -> Optional[LLMResult]:
        if not self.groq_api_key:
            return None
        model = self.groq_orchestrator_model if role == "orchestrator" else self.groq_synthesis_model
        try:
            from groq import Groq

            client = Groq(api_key=self.groq_api_key, timeout=20.0)
            completion = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            text = (completion.choices[0].message.content or "").strip()
            if text:
                return LLMResult(text=text, provider="groq", model=model, mode="groq")
        except Exception as exc:
            logger.warning("Groq request failed on %s: %s", model, type(exc).__name__)
        return None
