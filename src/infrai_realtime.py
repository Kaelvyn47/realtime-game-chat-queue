import asyncio
import os
from collections.abc import Mapping
from typing import Any

import httpx


class InfraiError(Exception):
    def __init__(self, code: str, detail: Mapping[str, Any], status_code: int) -> None:
        super().__init__(code)
        self.code = code
        self.detail = dict(detail)
        self.status_code = status_code


class InfraiRealtime:
    def __init__(self, api_key: str, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._client = httpx.AsyncClient(
            base_url="https://api.infrai.cc",
            headers={"Authorization": f"Bearer {api_key}"},
            transport=transport,
            timeout=10.0,
        )

    @classmethod
    def from_environment(cls) -> "InfraiRealtime":
        return cls(os.environ["INFRAI_API_KEY"])

    async def close(self) -> None:
        await self._client.aclose()

    async def create_channel(self, channel: str) -> dict[str, Any]:
        return await self._request(
            "POST",
            "/v1/realtime/channel/create",
            json={"channel": channel},
            idempotency_key=f"channel:{channel}",
        )

    async def issue_token(self, client_id: str, channel: str) -> dict[str, Any]:
        return await self._request(
            "POST",
            "/v1/realtime/token/issue",
            json={
                "client_id": client_id,
                "channels": [channel],
                "capabilities": ["subscribe", "publish"],
                "ttl_seconds": 900,
            },
            idempotency_key=f"token:{channel}:{client_id}",
        )

    async def publish(self, channel: str, event: str, data: Mapping[str, Any], account_id: str, event_id: str) -> dict[str, Any]:
        return await self._request(
            "POST",
            "/v1/realtime/publish",
            json={"channel": channel, "event": event, "data": dict(data), "account_id": account_id},
            idempotency_key=event_id,
        )

    async def presence(self, channel: str) -> dict[str, Any]:
        path = "/v1/realtime/presence/get/{channel}".replace("{channel}", channel)
        return await self._request("GET", path)

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json: Mapping[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else None
        for attempt in range(4):
            response = await self._client.request(method=method, url=path, json=json, headers=headers)
            try:
                envelope = response.json()
            except ValueError as exc:
                response.raise_for_status()
                raise httpx.DecodingError("Infrai returned a non-JSON response", request=response.request) from exc

            if response.status_code == 429 and attempt < 3:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 0.25 * (2**attempt)
                await asyncio.sleep(delay)
                continue

            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(str(error.get("code", "request rejected")), error, response.status_code)
            response.raise_for_status()
            data = envelope.get("data")
            return data if isinstance(data, dict) else {"value": data}
        raise RuntimeError("retry loop ended unexpectedly")
