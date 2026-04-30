from __future__ import annotations

from .topics import Topic
from .ws import UnbalancedWsClient


async def send_scatter_plan(ws: UnbalancedWsClient, *, source: str, targets: list[str], selected: list[str]) -> None:
    await ws.send(
        Topic.COMMAND_SCATTER_PLAN_START,
        {"source": source, "targets": targets, "selected": selected},
    )


async def send_gather_plan(ws: UnbalancedWsClient, *, selected: list[str]) -> None:
    await ws.send(Topic.COMMAND_GATHER_PLAN_START, {"selected": selected})
