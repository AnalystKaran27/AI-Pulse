"""The shape of a finished story, whichever pipeline produced it."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from collectors.base import RawItem

CATEGORIES = (
    "models", "tools", "research", "policy", "cyber", "compute", "money", "adoption",
)
Label = Literal["confirmed", "reported", "rumour"]

# Stories scoring at least this much count as "worth your time".
WORTH_READING = 7.0


@dataclass(frozen=True)
class Story:
    key: str
    headline: str
    why_it_matters: str
    summary: str
    category: str
    score: float
    label: Label
    published_at: datetime
    items: list[RawItem]
    companies: list[str] = field(default_factory=list)
    countries: list[str] = field(default_factory=list)
    lat: float | None = None
    lon: float | None = None
    work_relevant: bool = False
    mood: str | None = None
    mood_reason: str | None = None
