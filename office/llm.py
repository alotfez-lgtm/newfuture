# -*- coding: utf-8 -*-
"""
llm.py — طبقة النموذج اللغوي.
تعمل بواجهات متوافقة مع OpenAI (Groq / Gemini / OpenRouter / Ollama محلي).
إذا لم يتوفر مفتاح أو انقطع الإنترنت => يعمل النظام بالمحرك المحلي (بدون ذكاء اصطناعي خارجي).
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

# إعدادات جاهزة لمستويات مجانية (بدون بطاقة ائتمان في الغالب)
PRESETS = {
    "gemini": {
        "label": "Google Gemini — الطبقة المجانية",
        "base": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "model": "gemini-2.5-flash",
        "env": "GEMINI_API_KEY",
        "free_note": "مFlash/Flash-Lite مجانية ضمن حصص يومية لكل مشروع (الأرقام تظهر في AI Studio).",
    },
    "groq": {
        "label": "Groq — مجاني وسريع",
        "base": "https://api.groq.com/openai/v1",
        "model": "openai/gpt-oss-120b",
        "env": "GROQ_API_KEY",
        "free_note": "1,000 طلب/يوم و200,000 توكن/يوم لكل نموذج (30 طلب/دقيقة).",
    },
    "openrouter": {
        "label": "OpenRouter — نماذج :free",
        "base": "https://openrouter.ai/api/v1",
        "model": "openai/gpt-oss-120b:free",
        "env": "OPENROUTER_API_KEY",
        "free_note": "50 طلب/يوم مجاناً (ترتفع إلى 1,000 بعد شراء 10$ رصيد مرة واحدة).",
    },
    "ollama": {
        "label": "Ollama — نموذج محلي بالكامل",
        "base": "http://localhost:11434/v1",
        "model": "qwen3:8b",
        "env": "OLLAMA_API_KEY",
        "free_note": "مجاناً بلا إنترنت — يحتاج ذاكرة 8GB+ ونموذجاً محلياً مناسباً.",
    },
}

# تقدير التكلفة (دولار) — النماذج المجانية = 0
COST_PER_1M = {
    "gemini-2.5-flash": 0.0,
    "openai/gpt-oss-120b": 0.0,
    "openai/gpt-oss-120b:free": 0.0,
    "qwen3:8b": 0.0,
}


class LLM:
    """غلاف بسيط وآمن حول واجهة chat/completions."""

    def __init__(self, provider: str | None = None):
        self.provider = (provider or os.getenv("OFFICE_LLM_PROVIDER") or "").strip().lower()
        self.base = os.getenv("OFFICE_LLM_BASE", "").strip()
        self.model = os.getenv("OFFICE_LLM_MODEL", "").strip()
        self.key = os.getenv("OFFICE_LLM_KEY", "").strip()
        self.label = ""
        self.free_note = ""
        self.error = None

        if self.provider in PRESETS:
            p = PRESETS[self.provider]
            self.base = self.base or p["base"]
            self.model = self.model or p["model"]
            self.key = self.key or os.getenv(p["env"], "").strip()
            self.label = p["label"]
            self.free_note = p["free_note"]
        elif self.base and (self.key or "localhost" in self.base or "127.0.0.1" in self.base):
            self.label = "نموذج مخصص (OpenAI-compatible)"
            self.free_note = "تكلفة حسب مزوّدك."
        else:
            self.provider = "local"
            self.label = "المحرك المحلي (بدون إنترنت)"
            self.free_note = "يعتمد على قواعد جاهزة — لا يحتاج إنترنت ولا مفتاح."

        if self.provider == "ollama" and not self.key:
            self.key = "ollama"  # Ollama لا يحتاج مصادقة
        if self.provider == "local":
            self.key = ""

        self.usage = {"requests": 0, "prompt_tokens": 0, "completion_tokens": 0, "cost_usd": 0.0}

    # ------------------------------------------------------------------
    @property
    def online(self) -> bool:
        return bool(self.key and self.base) and self.provider != "local"

    def describe(self) -> dict:
        return {
            "provider": self.provider or "local",
            "label": self.label,
            "model": self.model,
            "base": self.base,
            "free_note": self.free_note,
            "online": self.online,
            "error": self.error,
            "usage": dict(self.usage),
        }

    # ------------------------------------------------------------------
    def chat(self, system: str, user: str, temperature: float = 0.35,
             max_tokens: int = 900, timeout: int = 30) -> str | None:
        """يرجع نصاً أو None عند الفشل (والنظام عندها يستخدم المحرك المحلي)."""
        if not self.online:
            self.error = "لا يوجد مفتاح API — يعمل المحرك المحلي."
            return None
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        req = urllib.request.Request(
            self.base.rstrip("/") + "/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.key}",
                "HTTP-Referer": "https://alotfez-lgtm.github.io/newfuture/",
                "X-Title": "NewFuture Virtual Office",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            text = data["choices"][0]["message"]["content"].strip()
            u = data.get("usage", {}) or {}
            self.usage["requests"] += 1
            self.usage["prompt_tokens"] += int(u.get("prompt_tokens", 0) or 0)
            self.usage["completion_tokens"] += int(u.get("completion_tokens", 0) or 0)
            rate = COST_PER_1M.get(self.model, 0.0)
            self.usage["cost_usd"] += (self.usage["prompt_tokens"] + self.usage["completion_tokens"]) / 1_000_000 * rate
            self.error = None
            return text
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "ignore")[:300]
            self.error = f"HTTP {e.code}: {detail}"
        except Exception as e:  # noqa: BLE001
            self.error = f"{type(e).__name__}: {e}"
        return None


def llm_from_env() -> LLM:
    return LLM()
