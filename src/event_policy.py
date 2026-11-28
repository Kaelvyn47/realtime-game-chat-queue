from dataclasses import dataclass
from enum import Enum


class Disposition(str, Enum):
    PUBLISH = "published"
    REVIEW = "queued_for_review"


@dataclass(frozen=True)
class PlayerEvent:
    event_id: str
    player_id: str
    kind: str
    text: str


class EventPolicy:
    def __init__(self, review_terms: frozenset[str]) -> None:
        self.review_terms = review_terms

    def decide(self, event: PlayerEvent) -> Disposition:
        words = {word.strip(".,!?;:").lower() for word in event.text.split()}
        needs_review = event.kind == "player_asset" and bool(words & self.review_terms)
        return Disposition.REVIEW if needs_review else Disposition.PUBLISH

