"""Runs a catch-up in the background and reports progress as it goes."""

import asyncio
import logging
from collections.abc import AsyncIterator, Callable, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from collectors.base import Collector, RawItem
from pipeline.story import Story
from store.db import Store

log = logging.getLogger("ai_pulse")

FIRST_RUN_LOOKBACK = timedelta(days=7)

Event = dict[str, Any]


class Run:
    """One catch-up. Keeps its events so a page that reconnects can replay them."""

    def __init__(self, id: int):
        self.id = id
        self.events: list[Event] = []
        self.finished = False
        self._changed = asyncio.Condition()

    async def emit(self, event: Event, last: bool = False) -> None:
        async with self._changed:
            self.events.append(event)
            self.finished = last
            self._changed.notify_all()

    async def stream(self) -> AsyncIterator[Event]:
        sent = 0
        while True:
            async with self._changed:
                await self._changed.wait_for(lambda: len(self.events) > sent or self.finished)
                pending = self.events[sent:]
                finished = self.finished
            for event in pending:
                yield event
            sent += len(pending)
            if finished:
                return


class Runner:
    def __init__(
        self,
        store: Store,
        collectors: Sequence[Collector],
        build_stories: Callable[[list[RawItem]], list[Story]],
        timeout: float = 20.0,
    ):
        self.store = store
        self.collectors = collectors
        self.build_stories = build_stories
        self.timeout = timeout
        self.current: Run | None = None
        self._task: asyncio.Task | None = None

    @property
    def busy(self) -> bool:
        return self.current is not None and not self.current.finished

    def start(self) -> Run:
        """Start a run, or hand back the one already going."""
        if not self.busy:
            self.current = Run(self.store.start_run())
            self._task = asyncio.create_task(self._execute(self.current))
        return self.current

    async def _execute(self, run: Run) -> None:
        try:
            started = datetime.now(UTC)
            health = self.store.source_health()
            results = await asyncio.gather(
                *(self._collect(run, c, health.get(c.id), started) for c in self.collectors)
            )
            source_ok = {c.id: r is not None for c, r in zip(self.collectors, results)}
            items = [item for r in results if r is not None for item in r]
            totals = self.store.finish_run(run.id, self.build_stories(items), source_ok, started)
            await run.emit({"type": "done", **totals}, last=True)
        except Exception:
            log.exception("Catch-up failed")
            # Tell the page first: marking the run may fail for the same reason it did.
            await run.emit({"type": "failed"}, last=True)
            self.store.fail_run(run.id)

    async def _collect(
        self, run: Run, collector: Collector, health: dict | None, now: datetime
    ) -> list[RawItem] | None:
        """Fetch one source. Returns None if it failed: one bad source never stops a run."""
        last_success = health and health["last_success_at"]
        since = datetime.fromisoformat(last_success) if last_success else now - FIRST_RUN_LOOKBACK
        await run.emit({"type": "source", "id": collector.id, "status": "checking"})
        try:
            items = await asyncio.wait_for(collector.fetch(since), self.timeout)
        except Exception as error:
            # Only the kind of error: messages can contain URLs with keys in them.
            log.warning("%s failed: %s", collector.name, type(error).__name__)
            await run.emit({"type": "source", "id": collector.id, "status": "failed"})
            return None
        await run.emit({"type": "source", "id": collector.id, "status": "ok"})
        return items
