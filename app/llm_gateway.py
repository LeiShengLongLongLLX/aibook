from __future__ import annotations

import json
from typing import Any

import httpx

from app.config import get_settings


class LLMError(Exception):
    pass


def llm_enabled() -> bool:
    settings = get_settings()
    return bool(settings.llm_base_url and settings.llm_api_key)


def chat_completion(
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.2,
    timeout: float = 30.0,
) -> str:
    settings = get_settings()
    if not llm_enabled():
        raise LLMError("未配置 LLM，已降级为本地规则解析")

    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.llm_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.llm_model,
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
