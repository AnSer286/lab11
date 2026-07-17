"""Docker-integration fixtures for ЛР 11.

The ``compose_stack`` fixture brings the whole stack up with docker compose and
tears it down afterwards. If Docker is not available the fixture skips, so the
suite stays green on machines without a running daemon.
"""

from __future__ import annotations

import shutil
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _run(cmd: list[str], timeout: float | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
    )


def docker_available() -> bool:
    """True if the docker CLI exists and the daemon answers within 15s."""
    if shutil.which("docker") is None:
        return False
    try:
        proc = _run(["docker", "info", "--format", "{{.ServerVersion}}"], timeout=15)
    except subprocess.TimeoutExpired:
        return False
    return proc.returncode == 0


def _wait_http(url: str, timeout: float = 120.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return
        except (urllib.error.URLError, OSError):
            pass
        time.sleep(1.0)
    raise TimeoutError(f"{url} not ready within {timeout}s")


@pytest.fixture(scope="session")
def compose_stack():
    """Bring the compose stack up (build + start), yield the python base URL."""
    if not docker_available():
        pytest.skip("Docker daemon not available")

    up = _run(["docker", "compose", "up", "-d", "--build"], timeout=600)
    if up.returncode != 0:
        pytest.fail("docker compose up failed:\n" + up.stderr)

    try:
        _wait_http("http://127.0.0.1:8000/health", timeout=180)
        yield "http://127.0.0.1:8000"
    finally:
        _run(["docker", "compose", "down", "-v"], timeout=120)
