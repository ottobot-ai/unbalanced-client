from __future__ import annotations

from dataclasses import dataclass

from .models import AuthStatus, Config, History, Operation, State, Unraid
from .rest import UnbalancedRestClient


@dataclass(slots=True)
class ReadOnlySnapshot:
    auth: AuthStatus
    config: Config
    state: State
    operation: Operation | None
    history: History
    storage: Unraid
    logs: list[str]


class ReadOnlyUnbalancedClient:
    """Safe convenience wrapper around read-only Unbalanced endpoints."""

    def __init__(self, rest: UnbalancedRestClient):
        self.rest = rest

    def fetch_snapshot(self, *, include_logs: bool = True) -> ReadOnlySnapshot:
        auth = self.rest.auth_status()
        config = self.rest.get_config()
        state = self.rest.get_state()
        operation = self.rest.get_operation()
        history = self.rest.get_history()
        storage = self.rest.get_storage()
        logs = self.rest.get_logs() if include_logs else []
        return ReadOnlySnapshot(
            auth=auth,
            config=config,
            state=state,
            operation=operation,
            history=history,
            storage=storage,
            logs=logs,
        )

    def locate_path(self, route: str) -> list[str]:
        return self.rest.locate(route)
