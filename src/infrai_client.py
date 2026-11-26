from __future__ import annotations

import os
import time
from typing import Any

import requests


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, key: str | None = None, base_url: str | None = None, session: Any = None) -> None:
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.base_url = (base_url or os.environ.get("INFRAI_BASE_URL", "https://api.infrai.cc/v1")).rstrip("/")
        self.session = session or requests.Session()

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        for attempt in range(4):
            response = self.session.request(
                method=method,
                url=f"{self.base_url}{path}",
                headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
                json=body,
                timeout=20,
            )
            envelope = response.json()
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                if response.status_code == 429 and attempt < 3:
                    retry_after = response.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, response.status_code)
            if response.status_code >= 500:
                raise requests.HTTPError(f"Infrai transport status {response.status_code}")
            return envelope
        raise requests.HTTPError("Infrai request retry budget exhausted")

    def create_bucket(self, name: str) -> dict[str, Any]:
        return self.request("POST", "/storage/bucket/create", {"name": name})

    def delete_bucket(self, bucket: str) -> dict[str, Any]:
        return self.request("DELETE", f"/storage/bucket/delete/{bucket}")

    def create_room(self, body: dict[str, Any]) -> dict[str, Any]:
        return self.request("POST", "/rtc/room/create", body)

    def delete_room(self, room: str) -> dict[str, Any]:
        return self.request("DELETE", f"/rtc/room/delete/{room}")

    def issue_rtc_token(self, body: dict[str, Any]) -> dict[str, Any]:
        return self.request("POST", "/rtc/token/issue", body)

    def presign_object(self, bucket: str, key: str, body: dict[str, Any]) -> dict[str, Any]:
        return self.request("POST", f"/storage/object/presign/{bucket}/{key}", body)
