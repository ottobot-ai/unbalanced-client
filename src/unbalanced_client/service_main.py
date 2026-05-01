from __future__ import annotations

import logging

from .service import run_observer_loop
from .service_config import ServiceConfig


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    config = ServiceConfig.from_env()
    run_observer_loop(config)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
