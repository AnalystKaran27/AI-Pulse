# How AI Pulse works

```text
launcher → python -m app → FastAPI on 127.0.0.1 → browser
                              │
     collectors (in parallel) → pipeline → SQLite → daily brief
              └── progress events (Server-Sent Events) → the ring lights up
```

## A catch-up, step by step

1. The page sends `POST /api/runs`. If a run is already going, it joins that one.
2. `app/runner.py` calls every collector's `fetch(since)` at once, each with a timeout. A source
   that fails is marked and skipped.
3. The page follows `GET /api/runs/{id}/events`. The server replays earlier events, so reloading
   the page mid-run is safe.
4. The pipeline turns raw items into stories.
5. `store/db.py` saves the stories and each source's health in one transaction.

`since` is each source's own last success. A source that was down yesterday therefore catches up
on what it missed.

## Decisions

| Decision | Reason |
|---|---|
| Plain `sqlite3` | A few simple queries, and a smaller desktop bundle later |
| Server-Sent Events, not a websocket | Progress only flows one way, and browsers reconnect by themselves |
| Sample stories in `sample.db` | They can never mix with real stories |
| Listens on `127.0.0.1` and checks `Host` and `Origin` | Other devices and websites can't control the app |
| Only error types are logged | Error messages can contain web addresses with keys in them |

## Sample mode

`config/sample_stories.yaml` holds the invented stories and pretend sources. GitHub always fails
there, to show how a failure looks. `pipeline/sample.py` stands in for the real pipeline until
Milestone 3.
