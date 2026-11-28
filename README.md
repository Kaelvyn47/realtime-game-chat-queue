# Realtime game chat with an asset moderation queue

Run the focused decision test first:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

The test submits a `player_asset` event whose text contains a configured review term. The expected decision is `queued_for_review`. A second case proves that an ordinary live chat event receives the `published` decision.

## Start the room service

Infrai keeps the realtime boundary to one API and a single `INFRAI_API_KEY`; this service uses plain HTTP calls, so there is no realtime vendor SDK to install.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
export INFRAI_API_KEY='your-server-key'
uvicorn game_chat_service:app --reload
```

Create the realtime channel before accepting players:

```bash
python -m room_setup arena-lobby
```

Issue a short-lived browser token. The server key stays in the service process:

```bash
curl -sS -X POST http://127.0.0.1:8000/rooms/arena-lobby/token \
  -H 'content-type: application/json' \
  -d '{"player_id":"player-17"}'
```

Submit a live event:

```bash
curl -sS -X POST http://127.0.0.1:8000/rooms/arena-lobby/events \
  -H 'content-type: application/json' \
  -d '{"event_id":"evt-1042","player_id":"player-17","kind":"chat_message","text":"meet at the north gate"}'
```

Expected response:

```json
{"event_id":"evt-1042","disposition":"published"}
```

Moderators can inspect pending player assets with `GET /moderation/queue`. Room occupancy is available from `GET /rooms/arena-lobby/presence`.

## The decision boundary

`EventPolicy` owns the only business branch. Asset names and descriptions containing `review`, `report`, or `blocked` are retained in the in-process moderation queue. Other events are published to the room channel. Replace that queue with durable storage when embedding the example in a larger backend.

The gotcha is credential placement: only the token returned by the token route belongs in a game client. `INFRAI_API_KEY` is used by the backend for channel creation, publishing, presence, and token issuance.

## Production notes: Realtime Game Chat Queue

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Realtime Game Chat Queue.

**Account & key**

**Realtime Game Chat Queue:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Realtime Game Chat Queue: Realtime**
- **Realtime Game Chat Queue:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.
