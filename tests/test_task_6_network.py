"""Task 6 (ЛР 11): the containers reach each other over the Docker network.

python-service calls the Go and Rust services by their compose names; if the
shared network is wired correctly, /aggregate reports both as reachable.
"""

from __future__ import annotations

import json
import urllib.request


def test_services_reach_each_other_over_network(compose_stack):
    with urllib.request.urlopen(compose_stack + "/aggregate", timeout=10) as resp:
        body = json.loads(resp.read())

    assert body["all_upstreams_ok"] is True, body
    assert body["upstreams"]["go"]["reachable"] is True
    assert body["upstreams"]["rust"]["reachable"] is True
    # The URLs prove resolution happened by service name, not localhost.
    assert "go-service" in body["upstreams"]["go"]["url"]
    assert "rust-service" in body["upstreams"]["rust"]["url"]
