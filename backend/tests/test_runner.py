import asyncio
from datetime import UTC, datetime, timedelta

from app.runner import Runner
from collectors.sample import load_sample, sample_collectors
from pipeline.sample import build_stories
from pipeline.story import CATEGORIES
from store.db import Store


class Recorder:
    """A collector that remembers what it was asked for."""

    id = name = "recorder"

    def __init__(self, error=None, wait=0):
        self.error, self.wait, self.since = error, wait, []

    async def fetch(self, since):
        self.since.append(since)
        await asyncio.sleep(self.wait)
        if self.error:
            raise self.error
        return []


def run_once(runner):
    async def go():
        return [event async for event in runner.start().stream()]

    return asyncio.run(go())


def test_full_sample_run(tmp_path):
    store = Store(tmp_path / "t.db")
    runner = Runner(store, sample_collectors(0), build_stories)
    events = run_once(runner)

    assert events[-1] == {"type": "done", "new_stories": 25, "worth_reading": 5}
    final = {e["id"]: e["status"] for e in events if e["type"] == "source"}
    assert final.pop("github") == "failed"
    assert set(final.values()) == {"ok"}
    assert len(store.brief()) == 5

    assert run_once(runner)[-1]["new_stories"] == 0


def test_slow_source_is_skipped(tmp_path):
    runner = Runner(Store(tmp_path / "t.db"), [Recorder(wait=5)], build_stories, timeout=0.01)
    events = run_once(runner)
    assert events[-2]["status"] == "failed"
    assert events[-1]["type"] == "done"


def test_a_failed_source_catches_up_from_its_last_success(tmp_path):
    source = Recorder()
    runner = Runner(Store(tmp_path / "t.db"), [source], build_stories)
    run_once(runner)
    assert datetime.now(UTC) - source.since[0] > timedelta(days=6)

    source.error = ConnectionError("https://api.example.com?key=secret")
    run_once(runner)
    source.error = None
    run_once(runner)
    assert source.since[1] == source.since[2] > source.since[0]


def test_error_details_stay_out_of_the_log(tmp_path, caplog):
    source = Recorder(error=ConnectionError("https://api.example.com?key=secret"))
    run_once(Runner(Store(tmp_path / "t.db"), [source], build_stories))
    assert "recorder failed" in caplog.text
    assert "secret" not in caplog.text


def test_pipeline_crash_is_reported_and_next_run_works(tmp_path):
    def crash(items):
        raise RuntimeError("boom")

    runner = Runner(Store(tmp_path / "t.db"), [Recorder()], crash)
    assert run_once(runner)[-1] == {"type": "failed"}
    assert not runner.busy
    runner.build_stories = build_stories
    assert run_once(runner)[-1]["type"] == "done"


def test_second_press_joins_the_same_run(tmp_path):
    runner = Runner(Store(tmp_path / "t.db"), sample_collectors(0), build_stories)

    async def go():
        first, second = runner.start(), runner.start()
        assert first is second
        async for _ in first.stream():
            pass

    asyncio.run(go())


def test_sample_file_is_complete():
    sample = load_sample()
    source_ids = {s["id"] for s in sample["sources"]}
    stories = sample["stories"]
    assert len({s["key"] for s in stories}) == len(stories) == 25
    assert {s["category"] for s in stories} == set(CATEGORIES)
    assert {s["label"] for s in stories} == {"confirmed", "reported", "rumour"}
    for story in stories:
        assert set(story["sources"]) <= source_ids, story["key"]
