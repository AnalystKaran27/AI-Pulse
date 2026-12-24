CREATE TABLE IF NOT EXISTS runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  started_at TEXT NOT NULL,
  finished_at TEXT,
  status TEXT NOT NULL CHECK (status IN ('running', 'done', 'failed', 'interrupted')),
  new_stories INTEGER NOT NULL DEFAULT 0,
  worth_reading INTEGER NOT NULL DEFAULT 0
);

-- One row per link we have seen. `excerpt` is short by design: never full articles.
CREATE TABLE IF NOT EXISTS items (
  id INTEGER PRIMARY KEY,
  url TEXT NOT NULL UNIQUE,
  source TEXT NOT NULL,
  title TEXT NOT NULL,
  category TEXT NOT NULL,
  excerpt TEXT NOT NULL DEFAULT '',
  engagement TEXT NOT NULL DEFAULT '{}',
  published_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS stories (
  id INTEGER PRIMARY KEY,
  key TEXT NOT NULL UNIQUE,
  first_run_id INTEGER NOT NULL REFERENCES runs(id),
  headline TEXT NOT NULL,
  why_it_matters TEXT NOT NULL,
  summary TEXT NOT NULL,
  category TEXT NOT NULL,
  score REAL NOT NULL CHECK (score BETWEEN 0 AND 10),
  label TEXT NOT NULL CHECK (label IN ('confirmed', 'reported', 'rumour')),
  companies TEXT NOT NULL DEFAULT '[]',
  countries TEXT NOT NULL DEFAULT '[]',
  lat REAL,
  lon REAL,
  work_relevant INTEGER NOT NULL DEFAULT 0,
  mood TEXT,
  mood_reason TEXT,
  published_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS stories_by_run ON stories(first_run_id, score DESC);

CREATE TABLE IF NOT EXISTS story_sources (
  story_id INTEGER NOT NULL REFERENCES stories(id) ON DELETE CASCADE,
  item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
  PRIMARY KEY (story_id, item_id)
);

CREATE TABLE IF NOT EXISTS source_health (
  source TEXT PRIMARY KEY,
  status TEXT NOT NULL CHECK (status IN ('ok', 'failed')),
  last_attempt_at TEXT NOT NULL,
  last_success_at TEXT
);

CREATE TABLE IF NOT EXISTS visits (
  id INTEGER PRIMARY KEY,
  at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
