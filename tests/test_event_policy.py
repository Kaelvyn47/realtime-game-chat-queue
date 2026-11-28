from event_policy import Disposition, EventPolicy, PlayerEvent


def test_player_asset_with_review_term_enters_moderation_queue() -> None:
    policy = EventPolicy(frozenset({"review", "report", "blocked"}))
    event = PlayerEvent(
        event_id="asset-7",
        player_id="player-17",
        kind="player_asset",
        text="review this guild banner",
    )

    assert policy.decide(event) is Disposition.REVIEW


def test_live_chat_event_is_published() -> None:
    policy = EventPolicy(frozenset({"review", "report", "blocked"}))
    event = PlayerEvent(
        event_id="evt-8",
        player_id="player-18",
        kind="chat_message",
        text="meet at the north gate",
    )

    assert policy.decide(event) is Disposition.PUBLISH

