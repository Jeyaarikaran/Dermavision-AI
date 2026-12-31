"""
Zero-dependency synchronous ASGI test client for FastAPI endpoints.
Replaces starlette.testclient.TestClient when httpx/httpx2 is not installed
in offline Python environments, executing the full ASGI stack (middlewares,
routing, HTTPBearer, RBAC dependencies, exception handlers) directly.
"""

from __future__ import annotations

import asyncio
import json as json_lib
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import unquote, urlsplit


@dataclass
class ASGIResponse:
    __test__ = False
    status_code: int
    headers: Dict[str, str]
    content: bytes

    @property
    def text(self) -> str:
        return self.content.decode("utf-8", errors="replace")

    def json(self) -> Any:
        return json_lib.loads(self.text)


class SyncASGIClient:
    """Minimal synchronous ASGI client compatible with FastAPI routes."""
    __test__ = False

    def __init__(self, app: Any):
        self.app = app

    def request(
        self,
        method: str,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        json: Any = None,
        data: Optional[bytes] = None,
    ) -> ASGIResponse:
        parsed = urlsplit(url)
        raw_headers: List[Tuple[bytes, bytes]] = []
        provided_names: set[str] = set()
        body_bytes = b""

        if headers:
            for k, v in headers.items():
                lower_k = k.lower()
                provided_names.add(lower_k)
                raw_headers.append((lower_k.encode("latin-1"), str(v).encode("latin-1")))

        if json is not None:
            body_bytes = json_lib.dumps(json).encode("utf-8")
            if "content-type" not in provided_names:
                raw_headers.append((b"content-type", b"application/json"))
        elif data is not None:
            body_bytes = data

        if "host" not in provided_names:
            raw_headers.append((b"host", b"testserver"))
        if "content-length" not in provided_names:
            raw_headers.append((b"content-length", str(len(body_bytes)).encode("latin-1")))

        raw_path_str = parsed.path or "/"
        decoded_path = unquote(raw_path_str)

        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.4"},
            "http_version": "1.1",
            "method": method.upper(),
            "scheme": "http",
            "path": decoded_path,
            "raw_path": raw_path_str.encode("utf-8"),
            "query_string": parsed.query.encode("utf-8"),
            "root_path": "",
            "headers": raw_headers,
            "client": ("127.0.0.1", 50000),
            "server": ("testserver", 80),
        }

        async def _call_app() -> ASGIResponse:
            sent_request = False
            status_code = 500
            resp_headers: Dict[str, str] = {}
            body_chunks: List[bytes] = []

            async def receive() -> Dict[str, Any]:
                nonlocal sent_request
                if not sent_request:
                    sent_request = True
                    return {"type": "http.request", "body": body_bytes, "more_body": False}
                return {"type": "http.disconnect"}

            async def send(message: Dict[str, Any]) -> None:
                nonlocal status_code
                msg_type = message["type"]
                if msg_type == "http.response.start":
                    status_code = int(message["status"])
                    for hk, hv in message.get("headers", []):
                        key = hk.decode("latin-1").lower()
                        val = hv.decode("latin-1")
                        if key in resp_headers:
                            resp_headers[key] = f"{resp_headers[key]}, {val}"
                        else:
                            resp_headers[key] = val
                elif msg_type == "http.response.body":
                    chunk = message.get("body", b"")
                    if chunk:
                        body_chunks.append(chunk)

            await self.app(scope, receive, send)
            return ASGIResponse(
                status_code=status_code,
                headers=resp_headers,
                content=b"".join(body_chunks),
            )

        return asyncio.run(_call_app())

    def get(self, url: str, headers: Optional[Dict[str, str]] = None) -> ASGIResponse:
        return self.request("GET", url, headers=headers)

    def post(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        json: Any = None,
        data: Optional[bytes] = None,
    ) -> ASGIResponse:
        return self.request("POST", url, headers=headers, json=json, data=data)

    def put(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        json: Any = None,
        data: Optional[bytes] = None,
    ) -> ASGIResponse:
        return self.request("PUT", url, headers=headers, json=json, data=data)

    def delete(self, url: str, headers: Optional[Dict[str, str]] = None) -> ASGIResponse:
        return self.request("DELETE", url, headers=headers)

    def options(self, url: str, headers: Optional[Dict[str, str]] = None) -> ASGIResponse:
        return self.request("OPTIONS", url, headers=headers)
