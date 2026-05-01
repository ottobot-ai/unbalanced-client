from __future__ import annotations

from datetime import datetime
from math import isfinite
from typing import Any

from .read_only import ReadOnlySnapshot


def _fmt_bytes(value: int | float | None) -> str:
    if value is None:
        return "unknown"
    value = float(value)
    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    idx = 0
    while value >= 1024 and idx < len(units) - 1:
        value /= 1024
        idx += 1
    return f"{value:.2f} {units[idx]}"


def _fmt_dt(value: datetime | None) -> str:
    if value is None:
        return "unknown"
    return value.isoformat()


def snapshot_to_dict(snapshot: ReadOnlySnapshot) -> dict[str, Any]:
    operation = None if snapshot.operation is None else snapshot.operation.model_dump(mode="json")
    return {
        "auth": snapshot.auth.model_dump(mode="json"),
        "config": snapshot.config.model_dump(mode="json"),
        "state": snapshot.state.model_dump(mode="json"),
        "operation": operation,
        "history": snapshot.history.model_dump(mode="json"),
        "storage": snapshot.storage.model_dump(mode="json"),
        "logs": list(snapshot.logs),
    }


def render_snapshot(snapshot: ReadOnlySnapshot) -> str:
    op = snapshot.operation
    lines: list[str] = []
    lines.append("Unbalanced read-only snapshot")
    lines.append(f"auth.enabled: {snapshot.auth.enabled}")
    lines.append(f"auth.authenticated: {snapshot.auth.authenticated}")
    lines.append(f"config.version: {snapshot.config.version}")
    lines.append(f"config.dryRun: {snapshot.config.dryRun}")
    lines.append(f"config.refreshRate: {snapshot.config.refreshRate}")
    lines.append(f"storage.state: {snapshot.storage.state}")
    lines.append(f"storage.numDisks: {snapshot.storage.numDisks}")
    lines.append(f"storage.free: {_fmt_bytes(snapshot.storage.free)}")
    lines.append(f"history.items: {len(snapshot.history.order)}")
    if op is None:
        lines.append("operation.active: false")
    else:
        lines.append("operation.active: true")
        lines.append(f"operation.id: {op.id}")
        lines.append(f"operation.kind: {op.opKind}")
        lines.append(f"operation.started: {_fmt_dt(op.started)}")
        lines.append(f"operation.dryRun: {op.dryRun}")
        lines.append(f"operation.bytesToTransfer: {_fmt_bytes(op.bytesToTransfer)}")
        lines.append(f"operation.bytesTransferred: {_fmt_bytes(op.deltaTransfer or op.bytesTransferred)}")
        lines.append(f"operation.completedPct: {op.completed:.2f}")
        speed = op.speed if isfinite(op.speed) else 0
        lines.append(f"operation.speed: {speed:.2f} MB/s")
        lines.append(f"operation.remaining: {op.remaining}")
        lines.append(f"operation.currentLine: {op.line}")
        lines.append(f"operation.commands: {len(op.commands)}")
    if snapshot.logs:
        lines.append("recent.logs:")
        for entry in snapshot.logs[-10:]:
            lines.append(f"  - {entry}")
    return "\n".join(lines)
