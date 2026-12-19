"""统一大模型客户端：兼容 OpenAI 协议端点与 Anthropic 协议，支持流式输出与无密钥降级。"""

from __future__ import annotations

import json
import re
from typing import Any, Iterator

from .._http import http_request_json


class LLMClient:
    """面向 OpenAI 兼容接口（OpenAI / Gemini / DeepSeek / 通义千问 / Ollama）与 Anthropic 的轻量客户端。"""

    def __init__(self, llm_config: dict[str, Any] | None = None) -> None:
        cfg = llm_config or {}
        self.provider = str(cfg.get("provider") or "openai_compatible").strip().lower()
        self.base_url = str(cfg.get("base_url") or "https://api.openai.com/v1").rstrip("/")
        self.api_key = str(cfg.get("api_key") or "").strip()
        self.model = str(cfg.get("model") or "gpt-4o-mini").strip()
        self.temperature = float(cfg.get("temperature", 0.4))
        self.timeout = float(cfg.get("timeout_seconds", 90))

    @property
    def is_configured(self) -> bool:
        if self.provider == "ollama" or "localhost" in self.base_url or "127.0.0.1" in self.base_url:
            return bool(self.model)
        return bool(self.api_key and self.model)

    def _headers(self) -> dict[str, str]:
        if self.provider == "anthropic":
            return {
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            }
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def complete(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float | None = None,
        json_mode: bool = False,
        max_tokens: int = 2400,
    ) -> str:
        if not self.is_configured:
            raise RuntimeError("尚未配置模型 API 密钥。")

        temp = self.temperature if temperature is None else temperature
        if self.provider == "anthropic":
            return self._complete_anthropic(messages, temperature=temp, max_tokens=max_tokens)

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temp,
            "max_tokens": max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        resp = http_request_json(
            "POST",
            f"{self.base_url}/chat/completions",
            headers=self._headers(),
            payload=payload,
            timeout=self.timeout,
        )
        if resp.status_code == 400 and json_mode:
            payload.pop("response_format", None)
            resp = http_request_json(
                "POST",
                f"{self.base_url}/chat/completions",
                headers=self._headers(),
                payload=payload,
                timeout=self.timeout,
            )
        resp.raise_for_status()
        data = resp.json()
        return str(data["choices"][0]["message"]["content"]).strip()

    def _complete_anthropic(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float,
        max_tokens: int,
    ) -> str:
        system_parts = [m["content"] for m in messages if m.get("role") == "system"]
        chat_msgs = [
            {"role": m["role"], "content": m["content"]}
            for m in messages
            if m.get("role") in {"user", "assistant"}
        ]
        payload: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": chat_msgs,
        }
        if system_parts:
            payload["system"] = "\n\n".join(system_parts)

        url = f"{self.base_url}/messages" if self.base_url.endswith("/v1") else f"{self.base_url}/v1/messages"
        resp = http_request_json("POST", url, headers=self._headers(), payload=payload, timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()
        blocks = data.get("content") or []
        return "\n".join(str(b.get("text") or "") for b in blocks if b.get("type") == "text").strip()

    def stream_complete(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float | None = None,
        max_tokens: int = 2200,
    ) -> Iterator[str]:
        if not self.is_configured:
            raise RuntimeError("尚未配置模型 API 密钥。")

        temp = self.temperature if temperature is None else temperature
        if self.provider == "anthropic":
            yield self._complete_anthropic(messages, temperature=temp, max_tokens=max_tokens)
            return

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temp,
            "max_tokens": max_tokens,
            "stream": True,
        }
        try:
            import httpx  # type: ignore
        except ModuleNotFoundError:
            yield self.complete(messages, temperature=temp, max_tokens=max_tokens)
            return

        with httpx.Client(timeout=self.timeout) as client:
            with client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                headers=self._headers(),
                json=payload,
            ) as resp:
                resp.raise_for_status()
                for line in resp.iter_lines():
                    if not line:
                        continue
                    cleaned = line.strip()
                    if not cleaned.startswith("data:"):
                        continue
                    data_str = cleaned[5:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data_str)
                        delta = chunk["choices"][0].get("delta", {})
                        token = delta.get("content")
                        if token:
                            yield str(token)
                    except (ValueError, KeyError, IndexError):
                        continue

    def complete_json(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.2,
        max_tokens: int = 2600,
    ) -> dict[str, Any]:
        raw = self.complete(messages, temperature=temperature, json_mode=True, max_tokens=max_tokens)
        return parse_json_object(raw)

    def test_connection(self) -> dict[str, Any]:
        if not self.is_configured:
            return {"ok": False, "message": "尚未填写模型 API 密钥或模型名称。"}
        try:
            reply = self.complete(
                [{"role": "user", "content": "请仅回复：连接正常"}],
                temperature=0.0,
                max_tokens=32,
            )
            return {"ok": True, "message": f"模型连通成功（{self.model}），返回：{reply[:40]}"}
        except Exception as exc:
            return {"ok": False, "message": f"模型连通失败：{exc}"}


def parse_json_object(raw_text: str) -> dict[str, Any]:
    """从模型输出中稳健提取 JSON 对象（兼容 markdown 代码块包裹）。"""
    cleaned = (raw_text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except ValueError:
        pass
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        parsed = json.loads(match.group(0))
        if isinstance(parsed, dict):
            return parsed
    raise ValueError("模型未返回合法的 JSON 对象。")
