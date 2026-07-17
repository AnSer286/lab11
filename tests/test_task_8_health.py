"""Task 8 (ЛР 11): every service reports a healthy container healthcheck.

Because python-service depends on the others with condition: service_healthy,
a fully-up stack means all three healthchecks pass. This test reads the health
status straight from `docker compose ps`.
"""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVICES = ("go-service", "rust-service", "python-service")


def _compose_ps() -> list[dict]:
    proc = subprocess.run(
        ["docker", "compose", "ps", "--format", "json"],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    proc.check_returncode()
    out = proc.stdout.strip()
    if not out:
        return []
    try:
        data = json.loads(out)
        return data if isinstance(data, list) else [data]
    except json.JSONDecodeError:
        # Older compose emits one JSON object per line.
        return [json.loads(line) for line in out.splitlines() if line.strip()]


def test_all_services_report_healthy(compose_stack):
    deadline = time.monotonic() + 90.0
    last: dict[str, str | None] = {}
    while time.monotonic() < deadline:
        by_service = {e.get("Service"): e for e in _compose_ps()}
        last = {svc: by_service.get(svc, {}).get("Health") for svc in SERVICES}
        if all(last.get(svc) == "healthy" for svc in SERVICES):
            return
        time.sleep(3.0)
    raise AssertionError(f"not all services healthy within timeout: {last}")
