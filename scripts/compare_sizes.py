"""Task 4 (ЛР 11): build the three images and compare their sizes.

Builds each service image with a known tag, reads its size via
`docker image inspect`, and prints a sorted table. Run from anywhere:

    python scripts/compare_sizes.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

IMAGES = [
    ("lab11/go-service", ROOT / "go-service"),
    ("lab11/rust-service", ROOT / "rust-service"),
    ("lab11/python-service", ROOT / "python-service"),
]


def _run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def docker_available() -> bool:
    proc = _run(["docker", "info", "--format", "{{.ServerVersion}}"])
    return proc.returncode == 0


def build(tag: str, context: Path) -> None:
    print(f"building {tag} …", flush=True)
    proc = _run(["docker", "build", "-t", tag, str(context)])
    if proc.returncode != 0:
        raise RuntimeError(f"build failed for {tag}:\n{proc.stderr}")


def image_size_bytes(tag: str) -> int:
    proc = _run(["docker", "image", "inspect", tag, "--format", "{{.Size}}"])
    if proc.returncode != 0:
        raise RuntimeError(f"inspect failed for {tag}:\n{proc.stderr}")
    return int(proc.stdout.strip())


def main() -> int:
    if not docker_available():
        print("Docker daemon is not available — start Docker and retry.", file=sys.stderr)
        return 2

    rows: list[tuple[str, int]] = []
    for tag, context in IMAGES:
        build(tag, context)
        rows.append((tag, image_size_bytes(tag)))

    rows.sort(key=lambda r: r[1])
    header = f"{'image':<24}{'size (MB)':>12}"
    print("\n" + header)
    print("-" * len(header))
    for tag, size in rows:
        print(f"{tag:<24}{size / 1_000_000:>12.1f}")

    smallest, largest = rows[0], rows[-1]
    ratio = largest[1] / smallest[1] if smallest[1] else float("inf")
    print(
        f"\nSmallest: {smallest[0]} ({smallest[1] / 1_000_000:.1f} MB); "
        f"largest: {largest[0]} ({largest[1] / 1_000_000:.1f} MB); "
        f"ratio x{ratio:.1f}."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
