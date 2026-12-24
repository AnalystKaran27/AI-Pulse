import json

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text('<html data-theme="dark"></html>')
    app = create_app(data_dir=tmp_path / "data", dist=dist, sample_speed=0)
    with TestClient(app, base_url="http://127.0.0.1") as client:
        yield client


def catch_up(client):
    run_id = client.post("/api/runs").json()["id"]
    text = client.get(f"/api/runs/{run_id}/events").text
    return [json.loads(line[6:]) for line in text.splitlines() if line.startswith("data: ")]


def test_first_open_then_catch_up_then_reset(client):
    home = client.get("/api/home").json()
    assert home["sample"] and home["brief"] == [] and home["last_run"] is None
    assert {s["status"] for s in home["sources"]} == {"idle"}

    assert catch_up(client)[-1]["type"] == "done"
    home = client.get("/api/home").json()
    assert len(home["brief"]) == 5
    assert home["brief"][0]["sources"]
    assert home["active_run_id"] is None

    assert client.post("/api/sample/reset").json() == {"ok": True}
    assert client.get("/api/home").json()["brief"] == []
    assert catch_up(client)[-1]["new_stories"] == 25


def test_theme_is_saved_and_applied_to_the_page(client):
    assert 'data-theme="dark"' in client.get("/").text
    assert client.put("/api/settings", json={"theme": "light"}).status_code == 200
    assert 'data-theme="light"' in client.get("/").text
    assert client.put("/api/settings", json={"theme": '"><script>'}).status_code == 422


def test_unknown_run(client):
    assert client.get("/api/runs/999/events").status_code == 404


def test_other_websites_are_kept_out(client):
    evil = client.post("/api/runs", headers={"Origin": "https://evil.example"})
    assert evil.status_code == 403
    assert client.get("/api/home", headers={"Host": "evil.example"}).status_code == 400
    assert client.post("/api/visits", headers={"Origin": "http://localhost:5173"}).is_success
