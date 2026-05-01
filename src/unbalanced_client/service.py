from __future__ import annotations

import logging
import time

from .client import UnbalancedClient
from .persistence import SnapshotStore
from .reporting import snapshot_to_dict
from .service_config import ServiceConfig

logger = logging.getLogger(__name__)


def run_observer_loop(config: ServiceConfig) -> None:
    config.state_dir.mkdir(parents=True, exist_ok=True)
    snapshot_store = SnapshotStore(config.state_dir / "snapshots", retention=config.snapshot_retention)

    logger.info("starting observer loop against %s", config.unbalanced_url)
    while True:
        client = UnbalancedClient(config.unbalanced_url)
        try:
            snapshot = client.read_only.fetch_snapshot(include_logs=True)
            payload = snapshot_to_dict(snapshot)
            path = snapshot_store.write_snapshot(payload)
            op = snapshot.operation
            if op is None:
                logger.info("snapshot written: %s active=false", path)
            else:
                logger.info(
                    "snapshot written: %s active=true id=%s pct=%.2f dryRun=%s",
                    path,
                    op.id,
                    op.completed,
                    op.dryRun,
                )
        except Exception:
            logger.exception("observer poll failed")
        finally:
            client.close()
        time.sleep(config.poll_interval_seconds)
