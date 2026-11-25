from __future__ import annotations

import json
from typing import Any

import httpx

from app.config import get_settings


class LLMError(Exception):
    pass


PROVIDERS = ("deepseek", "qwen", "kimi")


def resolve_provider(provider: str | None = None) -> tuple[str, str, str] | None:
    """返回 (base_url, api_key, model)。未配置密钥时返回 None。"""
    settings = get_settings()
    name = provider if provider in PROVIDERS else "deepseek"
    base = getattr(settings, f"{name}_base_url", "").strip()
    api_key = getattr(settings, f"{name}_api_key", "").strip()
    model = getattr(settings, f"{name}_model", "").strip()
    if api_key and base and model:
        return base, api_key, model
    if name == "deepseek" and settings.llm_api_key.strip() and settings.llm_base_url.strip():
        legacy_model = settings.llm_model.strip()
        if legacy_model in {"", "deepseek-chat", "deepseek-reasoner"}:
            legacy_model = settings.deepseek_model
        return settings.llm_base_url.strip(), settings.llm_api_key.strip(), legacy_model or model
    return None


def llm_enabled(provider: str | None = None) -> bool:
    return resolve_provider(provider) is not None


def chat_completion(
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.2,
    timeout: float = 30.0,
    provider: str | None = None,
) -> str:
    resolved = resolve_provider(provider)
    if not resolved:
        raise LLMError("未配置 LLM，已降级为本地规则解析")
    base_url, api_key, model = resolved

    url = base_url.rstrip("/") + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }

    last_error: Exception | None = None
    for _ in range(2):
        try:
            with httpx.Client(timeout=timeout) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        except Exception as exc:  # noqa: BLE001
            last_error = exc
    raise LLMError(f"LLM 调用失败: {last_error}")


def extract_json_object(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:].strip()
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < 0:
        raise ValueError("模型未返回 JSON")
    return json.loads(text[start : end + 1])
