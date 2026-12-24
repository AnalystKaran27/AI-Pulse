"""Fake collectors that replay invented stories, so the UI works before real sources do."""

import asyncio
from datetime import UTC, datetime, timedelta
from functools import cache
from pathlib import Path
from typing import Any

import yaml

from collectors.base import RawItem

SAMPLE_FILE = Path(__file__).resolve().parent.parent / "config" / "sample_stories.yaml"


@cache
def load_sample() -> dict[str, Any]:
    return yaml.safe_load(SAMPLE_FILE.read_text(encoding="utf-8"))


class SampleCollector:
    def __init__(self, id: str, name: str, delay: float, fails: bool = False):
        self.id = id
        self.name = name
        self.delay = delay
        self.fails = fails

    async def fetch(self, since: datetime) -> list[RawItem]:
        await asyncio.sleep(self.delay)
        if self.fails:
            raise ConnectionError("Sample failure, to show how the app copes")

        now = datetime.now(UTC)
        items = []
        for story in load_sample()["stories"]:
            published_at = now - timedelta(hours=story["hours_ago"])
            if self.id not in story["sources"] or published_at <= since:
                continue
            items.append(
                RawItem(
                    source=self.id,
                    title=story["headline"],
                    url=f"https://example.com/{self.id}/{story['key']}",
                    published_at=published_at,
                    category=story["category"],
                    excerpt=story["summary"],
                    hints={"sample_story": story["key"]},
                )
            )
        return items


def sample_collectors(speed: float = 1.0) -> list[SampleCollector]:
    """`speed` scales the pretend waiting time; tests use 0."""
    return [
        SampleCollector(s["id"], s["name"], s["delay"] * speed, s.get("fails", False))
        for s in load_sample()["sources"]
    ]
