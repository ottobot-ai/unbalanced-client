from __future__ import annotations

import json
from collections.abc import AsyncIterator

import websockets

from .models import Packet


class UnbalancedWsClient:
    def __init__(self, base_url: str, *, csrf_token: str = ""):
        self.base_url = base_url.rstrip("/")
        self.csrf_token = csrf_token
        self.websocket = None

    def ws_url(self) -> str:
        if self.base_url.startswith("https://"):
            root = "wss://" + self.base_url[len("https://") :]
        elif self.base_url.startswith("http://"):
            root = "ws://" + self.base_url[len("http://") :]
        else:
            root = self.base_url
        if self.csrf_token:
            return f"{root}/ws?csrf={self.csrf_token}"
        return f"{root}/ws"

    async def connect(self):
        self.websocket = await websockets.connect(self.ws_url())
        return self.websocket

    async def close(self) -> None:
        if self.websocket is not None:
            await self.websocket.close()
            self.websocket = None

    async def send(self, topic: str, payload):
        if self.websocket is None:
            raise RuntimeError("websocket not connected")
        await self.websocket.send(json.dumps({"topic": topic, "payload": payload}))

    async def recv(self) -> Packet:
        if self.websocket is None:
            raise RuntimeError("websocket not connected")
        raw = await self.websocket.recv()
        return Packet.model_validate(json.loads(raw))

    async def iter_packets(self) -> AsyncIterator[Packet]:
        if self.websocket is None:
            raise RuntimeError("websocket not connected")
        async for raw in self.websocket:
            yield Packet.model_validate(json.loads(raw))
