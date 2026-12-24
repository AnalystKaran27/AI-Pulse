"""All database access. Plain sqlite3, one short-lived connection per call."""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pipeline.story import WORTH_READING, Story

SCHEMA = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
SCHEMA_VERSION = 1


def _now() -> str:
    return datetime.now(UTC).isoformat()


class Store:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript(SCHEMA)
            db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            # The app was closed mid-run last time.
            db.execute("UPDATE runs SET status = 'interrupted' WHERE status = 'running'")

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        try:
            with db:  # commits, or rolls back if anything raised
                yield db
        finally:
            db.close()

    # Runs

    def start_run(self) -> int:
        with self._connect() as db:
            cur = db.execute(
                "INSERT INTO runs (started_at, status) VALUES (?, 'running')", (_now(),)
            )
            return cur.lastrowid

    def fail_run(self, run_id: int) -> None:
        with self._connect() as db:
            db.execute(
                "UPDATE runs SET status = 'failed', finished_at = ? WHERE id = ?",
                (_now(), run_id),
            )

    def finish_run(
        self, run_id: int, stories: list[Story], source_ok: dict[str, bool], attempted_at: datetime
    ) -> dict[str, int]:
        """Save everything from a run in one go.

        Source health is part of the same transaction: `last_success_at` decides where the
        next fetch starts, so it must only move forward if the stories were really saved.
        """
        new = worth = 0
        with self._connect() as db:
            for story in stories:
                if self._save_story(db, run_id, story):
                    new += 1
                    worth += story.score >= WORTH_READING
            at = attempted_at.isoformat()
            for source, ok in source_ok.items():
                db.execute(
                    """INSERT INTO source_health VALUES (?, ?, ?, ?)
                       ON CONFLICT (source) DO UPDATE SET
                         status = excluded.status,
                         last_attempt_at = excluded.last_attempt_at,
                         last_success_at = COALESCE(excluded.last_success_at, last_success_at)""",
                    (source, "ok" if ok else "failed", at, at if ok else None),
                )
            db.execute(
                """UPDATE runs SET status = 'done', finished_at = ?, new_stories = ?,
                   worth_reading = ? WHERE id = ?""",
                (_now(), new, worth, run_id),
            )
        return {"new_stories": new, "worth_reading": worth}

    def _save_story(self, db: sqlite3.Connection, run_id: int, s: Story) -> bool:
        """Insert the story, or just attach new sources if we already have it."""
        cur = db.execute(
            """INSERT INTO stories (key, first_run_id, headline, why_it_matters, summary,
                 category, score, label, companies, countries, lat, lon, work_relevant,
                 mood, mood_reason, published_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT (key) DO NOTHING""",
            (
                s.key, run_id, s.headline, s.why_it_matters, s.summary, s.category, s.score,
                s.label, json.dumps(s.companies), json.dumps(s.countries), s.lat, s.lon,
                s.work_relevant, s.mood, s.mood_reason, s.published_at.isoformat(),
            ),
        )
        is_new = cur.rowcount == 1
        for i in s.items:
            db.execute(
                """INSERT INTO items (url, source, title, category, excerpt, engagement,
                     published_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT (url) DO NOTHING""",
                (
                    i.url, i.source, i.title, i.category, i.excerpt,
                    json.dumps(i.engagement), i.published_at.isoformat(),
                ),
            )
            db.execute(
                """INSERT OR IGNORE INTO story_sources
                   SELECT s.id, i.id FROM stories s, items i WHERE s.key = ? AND i.url = ?""",
                (s.key, i.url),
            )
        return is_new

    def last_run(self) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM runs WHERE status = 'done' ORDER BY id DESC LIMIT 1"
            ).fetchone()
        return dict(row) if row else None

    # Stories

    def brief(self, limit: int = 5) -> list[dict[str, Any]]:
        """Top stories from the most recent run that found anything new."""
        with self._connect() as db:
            rows = db.execute(
                """SELECT * FROM stories
                   WHERE first_run_id = (SELECT MAX(first_run_id) FROM stories)
                   ORDER BY score DESC, published_at DESC LIMIT ?""",
                (limit,),
            ).fetchall()
            stories = []
            for row in rows:
                story = dict(row)
                story["companies"] = json.loads(story["companies"])
                story["countries"] = json.loads(story["countries"])
                story["work_relevant"] = bool(story["work_relevant"])
                story["sources"] = [
                    dict(r)
                    for r in db.execute(
                        """SELECT i.source, i.title, i.url FROM items i
                           JOIN story_sources ss ON ss.item_id = i.id
                           WHERE ss.story_id = ? ORDER BY i.published_at, i.id""",
                        (row["id"],),
                    )
                ]
                stories.append(story)
        return stories

    # Sources, visits, settings

    def source_health(self) -> dict[str, dict[str, Any]]:
        with self._connect() as db:
            return {r["source"]: dict(r) for r in db.execute("SELECT * FROM source_health")}

    def record_visit(self) -> str | None:
        """Note that the app was opened. Returns when it was last opened before now."""
        with self._connect() as db:
            previous = db.execute("SELECT at FROM visits ORDER BY id DESC LIMIT 1").fetchone()
            db.execute("INSERT INTO visits (at) VALUES (?)", (_now(),))
        return previous["at"] if previous else None

    def get_setting(self, key: str, default: str) -> str:
        with self._connect() as db:
            row = db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self._connect() as db:
            db.execute(
                """INSERT INTO settings VALUES (?, ?)
                   ON CONFLICT (key) DO UPDATE SET value = excluded.value""",
                (key, value),
            )

    def clear_stories(self) -> None:
        """Forget stories, runs and source history. Settings and visits stay."""
        with self._connect() as db:
            for table in ("story_sources", "items", "stories", "runs", "source_health"):
                db.execute(f"DELETE FROM {table}")
