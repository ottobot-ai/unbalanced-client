from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class ServiceConfig:
    unbalanced_url: str
    poll_interval_seconds: int = 300
    state_dir: Path = Path("/data")
    snapshot_retention: int = 288
    postgres_dsn: str | None = None
    unraid_base_url: str | None = None
    smartctl_bin: str = "smartctl"
    scrutiny_url: str | None = None
    enable_smart_collection: bool = False

    @classmethod
    def from_env(cls) -> "ServiceConfig":
        state_dir = Path(os.getenv("STATE_DIR", "/data"))
        return cls(
            unbalanced_url=os.environ["UNBALANCED_URL"].rstrip("/"),
            poll_interval_seconds=int(os.getenv("POLL_INTERVAL_SECONDS", "300")),
            state_dir=state_dir,
            snapshot_retention=int(os.getenv("SNAPSHOT_RETENTION", "288")),
            postgres_dsn=os.getenv("POSTGRES_DSN") or None,
            unraid_base_url=(os.getenv("UNRAID_BASE_URL") or "").rstrip("/") or None,
            smartctl_bin=os.getenv("SMARTCTL_BIN", "smartctl"),
            scrutiny_url=(os.getenv("SCRUTINY_URL") or "").rstrip("/") or None,
            enable_smart_collection=os.getenv("ENABLE_SMART_COLLECTION", "false").lower() in {"1", "true", "yes", "on"},
        )
