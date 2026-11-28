from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from event_policy import Disposition, EventPolicy, PlayerEvent
from infrai_realtime import InfraiError, InfraiRealtime


class EventRequest(BaseModel):
    event_id: str = Field(min_length=1)
    player_id: str = Field(min_length=1)
    kind: Literal["chat_message", "player_asset", "game_event"]
    text: str = Field(min_length=1, max_length=500)


class EventResult(BaseModel):
    event_id: str
    disposition: Literal["published", "queued_for_review"]


class TokenRequest(BaseModel):
    player_id: str = Field(min_length=1)


class ModerationItem(BaseModel):
    room: str
    event: EventRequest


app = FastAPI(title="Game chat room service")
policy = EventPolicy(frozenset({"review", "report", "blocked"}))
moderation_queue: list[ModerationItem] = []


def realtime_client() -> InfraiRealtime:
    return InfraiRealtime.from_environment()


def client_error(exc: InfraiError) -> HTTPException:
    status = exc.status_code if 400 <= exc.status_code < 500 else 502
    return HTTPException(status_code=status, detail={"code": exc.code, "error": exc.detail})


@app.post("/rooms/{room}/events", response_model=EventResult)
async def accept_event(room: str, request: EventRequest) -> EventResult:
    event = PlayerEvent(**request.model_dump())
    disposition = policy.decide(event)
    if disposition is Disposition.REVIEW:
        moderation_queue.append(ModerationItem(room=room, event=request))
        return EventResult(event_id=request.event_id, disposition=disposition.value)

    client = realtime_client()
    try:
        await client.publish(
            channel=room,
            event=request.kind,
            data={"event_id": request.event_id, "text": request.text},
            account_id=request.player_id,
            event_id=request.event_id,
        )
    except InfraiError as exc:
        raise client_error(exc) from exc
    finally:
        await client.close()
    return EventResult(event_id=request.event_id, disposition=disposition.value)


@app.post("/rooms/{room}/token")
async def room_token(room: str, request: TokenRequest) -> dict[str, Any]:
    client = realtime_client()
    try:
        return await client.issue_token(request.player_id, room)
    except InfraiError as exc:
        raise client_error(exc) from exc
    finally:
        await client.close()


@app.get("/rooms/{room}/presence")
async def room_presence(room: str) -> dict[str, Any]:
    client = realtime_client()
    try:
        return await client.presence(room)
    except InfraiError as exc:
        raise client_error(exc) from exc
    finally:
        await client.close()


@app.get("/moderation/queue", response_model=list[ModerationItem])
async def pending_moderation() -> list[ModerationItem]:
    return moderation_queue.copy()

