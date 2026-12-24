"""The local web app: a small API plus the built interface."""

import json
import mimetypes
import os
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.runner import Runner
from collectors.sample import sample_collectors
from pipeline.sample import build_stories
from store.db import Store

ROOT = Path(__file__).resolve().parents[2]
LOCAL_HOSTS = {"localhost", "127.0.0.1"}

# Some Windows machines map .js to text/plain, and browsers then refuse to run it.
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("font/woff2", ".woff2")


class SettingsIn(BaseModel):
    theme: Literal["dark", "light"]


def create_app(
    data_dir: Path | None = None, dist: Path | None = None, sample_speed: float = 1.0
) -> FastAPI:
    data_dir = data_dir or Path(os.environ.get("AI_PULSE_DATA_DIR") or ROOT / "data")
    dist = dist or ROOT / "frontend" / "dist"

    # Sample stories get their own file, so they can never mix with real ones later.
    store = Store(data_dir / "sample.db")
    runner = Runner(store, sample_collectors(sample_speed), build_stories)

    app = FastAPI(title="AI Pulse", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.runner = runner

    @app.middleware("http")
    async def same_machine_only(request: Request, call_next):
        """Stop other websites open in the browser from changing anything here."""
        origin = request.headers.get("origin")
        if request.method != "GET" and origin and urlsplit(origin).hostname not in LOCAL_HOSTS:
            return JSONResponse({"detail": "Not allowed"}, status_code=403)
        return await call_next(request)

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(LOCAL_HOSTS))

    @app.get("/api/health")
    def health():
        return {"app": "ai-pulse"}

    @app.get("/api/home")
    def home():
        seen = store.source_health()
        return {
            "sample": True,
            "theme": store.get_setting("theme", "dark"),
            "last_run": store.last_run(),
            "active_run_id": runner.current.id if runner.busy else None,
            "sources": [
                {
                    "id": c.id,
                    "name": c.name,
                    "status": seen[c.id]["status"] if c.id in seen else "idle",
                }
                for c in runner.collectors
            ],
            "brief": store.brief(),
        }

    @app.post("/api/visits")
    def visit():
        return {"previous": store.record_visit()}

    @app.put("/api/settings")
    def save_settings(settings: SettingsIn):
        store.set_setting("theme", settings.theme)
        return settings

    @app.post("/api/runs")
    async def start_run():
        return {"id": runner.start().id}

    @app.get("/api/runs/{run_id}/events")
    async def run_events(run_id: int):
        run = runner.current
        if run is None or run.id != run_id:
            raise HTTPException(404, "That catch-up is no longer running")

        async def stream():
            async for event in run.stream():
                yield f"data: {json.dumps(event)}\n\n"

        return StreamingResponse(
            stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"}
        )

    @app.post("/api/sample/reset")
    async def reset_sample():
        if runner.busy:
            raise HTTPException(409, "Wait for the current catch-up to finish")
        store.clear_stories()
        return {"ok": True}

    if (dist / "index.html").exists():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

        @app.get("/", response_class=HTMLResponse)
        def index():
            # Set the theme before the page paints, so light mode never flashes dark.
            theme = store.get_setting("theme", "dark")
            html = (dist / "index.html").read_text(encoding="utf-8")
            html = html.replace('data-theme="dark"', f'data-theme="{theme}"', 1)
            return HTMLResponse(html, headers={"Cache-Control": "no-store"})

    return app
