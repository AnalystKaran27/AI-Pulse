from datetime import UTC, datetime

import pytest

from collectors.base import RawItem
from pipeline.story import Story
from store.db import Store

NOW = datetime(2026, 1, 1, tzinfo=UTC)


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "test.db")


def make_story(key="a", score=8.0, source="blogs", **changes):
    item = RawItem(source, f"Title {key}", f"https://example.com/{source}/{key}", NOW, "models")
    defaults = dict(
        key=key, headline=f"Headline {key}", why_it_matters="Because", summary="Summary",
        category="models", score=score, label="confirmed", published_at=NOW, items=[item],
    )
    return Story(**(defaults | changes))


def finish(store, stories, source_ok=None):
    return store.finish_run(store.start_run(), stories, source_ok or {}, NOW)


def test_counts_only_new_stories(store):
    assert finish(store, [make_story("a", 8), make_story("b", 3)]) == {
        "new_stories": 2, "worth_reading": 1,
    }
    assert finish(store, [make_story("a", 8), make_story("c", 9)]) == {
        "new_stories": 1, "worth_reading": 1,
    }


def test_later_coverage_is_added_to_the_same_story(store):
    finish(store, [make_story("a", source="blogs")])
    finish(store, [make_story("a", source="hackernews")])
    [story] = store.brief()
    assert [s["source"] for s in story["sources"]] == ["blogs", "hackernews"]


def test_brief_is_best_five_first(store):
    finish(store, [make_story(str(n), score=n) for n in range(1, 9)])
    assert [s["score"] for s in store.brief()] == [8, 7, 6, 5, 4]


def test_brief_survives_a_run_with_nothing_new(store):
    finish(store, [make_story("a")])
    finish(store, [])
    assert [s["key"] for s in store.brief()] == ["a"]
    assert store.last_run()["new_stories"] == 0


def test_failed_source_keeps_its_last_success(store):
    finish(store, [], {"github": True})
    later = datetime(2026, 1, 2, tzinfo=UTC)
    store.finish_run(store.start_run(), [], {"github": False}, later)
    health = store.source_health()["github"]
    assert health["status"] == "failed"
    assert health["last_success_at"] == NOW.isoformat()
    assert health["last_attempt_at"] == later.isoformat()


def test_a_bad_story_saves_nothing_at_all(store):
    run = store.start_run()
    with pytest.raises(Exception):
        store.finish_run(run, [make_story("a"), make_story("b", score=99)], {"blogs": True}, NOW)
    assert store.brief() == []
    assert store.source_health() == {}


def test_run_left_open_is_marked_interrupted(store):
    run = store.start_run()
    Store(store.path)
    with store._connect() as db:
        status = db.execute("SELECT status FROM runs WHERE id = ?", (run,)).fetchone()[0]
    assert status == "interrupted"


def test_visits_and_settings(store):
    assert store.record_visit() is None
    assert store.record_visit() is not None
    assert store.get_setting("theme", "dark") == "dark"
    store.set_setting("theme", "light")
    store.clear_stories()
    assert store.get_setting("theme", "dark") == "light"
