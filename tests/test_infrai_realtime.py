import asyncio

import httpx

from infrai_realtime import InfraiRealtime


def test_publish_retries_with_the_same_idempotency_key() -> None:
    seen: list[httpx.Request] = []

    async def scenario() -> dict[str, object]:
        async def respond(request: httpx.Request) -> httpx.Response:
            seen.append(request)
            if len(seen) == 1:
                return httpx.Response(
                    429,
                    request=request,
                    headers={"Retry-After": "0"},
                    json={"ok": False, "data": None, "error": {}, "metadata": {}},
                )
            return httpx.Response(
                200,
                request=request,
                json={"ok": True, "data": {"accepted": True}, "error": None, "metadata": {}},
            )

        client = InfraiRealtime("test-key", transport=httpx.MockTransport(respond))
        try:
            return await client.publish("arena", "chat_message", {"text": "hi"}, "player-1", "evt-1")
        finally:
            await client.close()

    result = asyncio.run(scenario())

    assert result == {"accepted": True}
    assert [request.method for request in seen] == ["POST", "POST"]
    assert [request.headers["Idempotency-Key"] for request in seen] == ["evt-1", "evt-1"]
