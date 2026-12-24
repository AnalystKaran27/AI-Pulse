"""Stand-in pipeline for sample mode.

Sample items already know which story they belong to, so there is nothing to work out.
The real steps (dedup, score, label, select) replace this in Milestone 3.
"""

from collections import defaultdict

from collectors.base import RawItem
from collectors.sample import load_sample
from pipeline.story import Story


def build_stories(items: list[RawItem]) -> list[Story]:
    grouped: dict[str, list[RawItem]] = defaultdict(list)
    for item in items:
        grouped[item.hints["sample_story"]].append(item)

    stories = []
    for raw in load_sample()["stories"]:
        covered_by = grouped.get(raw["key"])
        if not covered_by:
            continue
        lat, lon = raw.get("coordinates") or (None, None)
        stories.append(
            Story(
                key=raw["key"],
                headline=raw["headline"],
                why_it_matters=raw["why"],
                summary=raw["summary"],
                category=raw["category"],
                score=raw["score"],
                label=raw["label"],
                published_at=min(i.published_at for i in covered_by),
                items=covered_by,
                companies=raw.get("companies", []),
                countries=raw.get("countries", []),
                lat=lat,
                lon=lon,
                work_relevant=raw.get("work", False),
                mood=raw.get("mood"),
                mood_reason=raw.get("mood_reason"),
            )
        )
    return stories
