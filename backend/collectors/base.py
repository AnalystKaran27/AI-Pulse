"""The one interface every source follows."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol


@dataclass(frozen=True)
class RawItem:
    """One thing a source told us about. `excerpt` stays short: never full articles."""

    source: str
    title: str
    url: str
    published_at: datetime
    category: str
    excerpt: str = ""
    engagement: dict[str, int] = field(default_factory=dict)
    hints: dict[str, Any] = field(default_factory=dict)


class Collector(Protocol):
    id: str
    name: str

    async def fetch(self, since: datetime) -> list[RawItem]:
        """Return items published after `since`. Raise on failure; the runner copes."""
        ...
