#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from unbalanced_client import UnbalancedClient  # noqa: E402
from unbalanced_client.reporting import render_snapshot  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Read-only Unbalanced status probe")
    parser.add_argument("base_url", help="Base URL, e.g. http://example-host:7090")
    parser.add_argument("--no-logs", action="store_true", help="Skip fetching log tail")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    client = UnbalancedClient(args.base_url)
    try:
        snapshot = client.read_only.fetch_snapshot(include_logs=not args.no_logs)
        print(render_snapshot(snapshot))
    finally:
        client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
