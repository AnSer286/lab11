"""Unit tests for python-service (no upstreams required)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "service": "python"}


def test_info():
    r = client.get("/info")
    assert r.status_code == 200
    assert r.json()["language"] == "Python"


def test_aggregate_marks_unreachable(monkeypatch):
    # Point upstreams at a dead port: /aggregate must degrade gracefully,
    # not raise, and report the upstreams as unreachable.
    monkeypatch.setenv("GO_URL", "http://127.0.0.1:1")
    monkeypatch.setenv("RUST_URL", "http://127.0.0.1:1")
    r = client.get("/aggregate")
    assert r.status_code == 200
    body = r.json()
    assert body["all_upstreams_ok"] is False
    assert set(body["upstreams"]) == {"go", "rust"}
    for item in body["upstreams"].values():
        assert item["reachable"] is False
