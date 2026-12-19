"""轻量级 HTTP 辅助层：优先使用 httpx，缺失时自动回退至 Python 标准库 urllib。"""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


@dataclass
class SimpleResponse:
    status_code: int
    content: bytes
    headers: dict[str, str]

    @property
    def text(self) -> str:
        return self.content.decode("utf-8", errors="replace")

    def json(self) -> Any:
        return json.loads(self.text)

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


def _append_params(url: str, params: dict[str, Any] | None) -> str:
    if not params:
        return url
    query = urlencode([(k, v) for k, v in params.items() if v is not None])
    if not query:
        return url
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}{query}"


def _with_basic_auth(headers: dict[str, str], auth: tuple[str, str] | None) -> dict[str, str]:
    merged = dict(headers)
    if auth:
        token = base64.b64encode(f"{auth[0]}:{auth[1]}".encode("utf-8")).decode("ascii")
        merged["Authorization"] = f"Basic {token}"
    return merged


def http_get(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    auth: tuple[str, str] | None = None,
    timeout: float = 10.0,
) -> SimpleResponse:
    try:
        import httpx  # type: ignore

        with httpx.Client(headers=headers, auth=auth, timeout=timeout, follow_redirects=True) as client:
            resp = client.get(url, params=params)
            return SimpleResponse(
                status_code=resp.status_code,
                content=resp.content,
                headers={k.lower(): v for k, v in resp.headers.items()},
            )
    except ModuleNotFoundError:
        pass

    target = _append_params(url, params)
    req_headers = _with_basic_auth(headers or {}, auth)
    req = Request(target, headers=req_headers, method="GET")
    try:
        with urlopen(req, timeout=timeout) as resp:
            return SimpleResponse(
                status_code=int(getattr(resp, "status", 200)),
                content=resp.read(),
                headers={k.lower(): v for k, v in resp.headers.items()},
            )
    except HTTPError as err:
        return SimpleResponse(
            status_code=int(err.code),
            content=err.read() if err.fp else b"",
            headers={k.lower(): v for k, v in (err.headers.items() if err.headers else [])},
        )


def http_request_json(
    method: str,
    url: str,
    *,
    payload: dict[str, Any],
    headers: dict[str, str] | None = None,
    timeout: float = 30.0,
) -> SimpleResponse:
    try:
        import httpx  # type: ignore

        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            resp = client.request(method.upper(), url, headers=headers, json=payload)
            return SimpleResponse(
                status_code=resp.status_code,
                content=resp.content,
                headers={k.lower(): v for k, v in resp.headers.items()},
            )
    except ModuleNotFoundError:
        pass

    req_headers = {"Content-Type": "application/json", **(headers or {})}
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = Request(url, data=body, headers=req_headers, method=method.upper())
    try:
        with urlopen(req, timeout=timeout) as resp:
            return SimpleResponse(
                status_code=int(getattr(resp, "status", 200)),
                content=resp.read(),
                headers={k.lower(): v for k, v in resp.headers.items()},
            )
    except HTTPError as err:
        return SimpleResponse(
            status_code=int(err.code),
            content=err.read() if err.fp else b"",
            headers={k.lower(): v for k, v in (err.headers.items() if err.headers else [])},
        )
