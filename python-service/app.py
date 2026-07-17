"""python-service — FastAPI service for the ЛР 11 containerisation lab.

Besides /health and /info it exposes /aggregate, which reaches the Go and Rust
services by their Docker-network names (task 6 — inter-container networking).
"""

from __future__ import annotations

import os

import httpx
from fastapi import FastAPI

app = FastAPI(title="lab11-python", version="1.0.0")


def _upstreams() -> dict[str, str]:
    """Upstream URLs, read at call time so compose env / tests can override them."""
    return {
        "go": os.getenv("GO_URL", "http://go-service:8080"),
        "rust": os.getenv("RUST_URL", "http://rust-service:8081"),
    }


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "python"}


@app.get("/info")
def info() -> dict:
    return {"service": "python", "language": "Python"}


@app.get("/aggregate")
def aggregate() -> dict:
    """Probe every upstream /health and report reachability over the network."""
    results: dict[str, dict] = {}
    for name, base in _upstreams().items():
        url = base.rstrip("/") + "/health"
        try:
            resp = httpx.get(url, timeout=5.0)
            results[name] = {
                "url": url,
                "reachable": resp.status_code == 200,
                "body": resp.json() if resp.status_code == 200 else None,
            }
        except httpx.HTTPError as exc:
            results[name] = {"url": url, "reachable": False, "error": str(exc)}
    all_ok = all(item["reachable"] for item in results.values())
    return {"service": "python", "all_upstreams_ok": all_ok, "upstreams": results}
