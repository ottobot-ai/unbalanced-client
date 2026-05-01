from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class SnapshotStore:
    root: Path
    retention: int = 288

    def __post_init__(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)

    def write_snapshot(self, payload: dict[str, Any]) -> Path:
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        path = self.root / f"snapshot-{ts}.json"
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        self._prune()
        return path

    def _prune(self) -> None:
        files = sorted(self.root.glob("snapshot-*.json"))
        excess = len(files) - self.retention
        if excess > 0:
            for path in files[:excess]:
                path.unlink(missing_ok=True)
