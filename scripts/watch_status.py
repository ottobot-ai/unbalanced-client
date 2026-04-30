#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from unbalanced_client import UnbalancedClient  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Read-only Unbalanced progress watcher")
    parser.add_argument("base_url", help="Base URL, e.g. http://example-host:7090")
    parser.add_argument("--interval", type=int, default=60, help="Polling interval in seconds")
    parser.add_argument("--iterations", type=int, default=0, help="Number of samples to collect (0 = run until stopped)")
    parser.add_argument("--until-inactive", action="store_true", help="Exit when no active operation remains")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    client = UnbalancedClient(args.base_url)
    count = 0
    try:
        while True:
            snapshot = client.read_only.fetch_snapshot(include_logs=False)
            op = snapshot.operation
            now = datetime.now().isoformat(timespec="seconds")
            if op is None:
                print(f"[{now}] active=false storage.state={snapshot.storage.state} history.items={len(snapshot.history.order)}")
                if args.until_inactive:
                    return 0
            else:
                transferred = op.deltaTransfer or op.bytesTransferred
                print(
                    f"[{now}] active=true id={op.id} dryRun={op.dryRun} pct={op.completed:.2f} "
                    f"speedMBps={op.speed:.2f} remaining={op.remaining} transferred={transferred} total={op.bytesToTransfer}"
                )
            count += 1
            if args.iterations and count >= args.iterations:
                return 0
            time.sleep(args.interval)
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
