from __future__ import annotations

from .read_only import ReadOnlyUnbalancedClient
from .rest import UnbalancedRestClient
from .ws import UnbalancedWsClient


class UnbalancedClient:
    def __init__(self, base_url: str, *, timeout: float = 30.0):
        self.base_url = base_url.rstrip("/")
        self.rest = UnbalancedRestClient(self.base_url, timeout=timeout)
        self.ws = UnbalancedWsClient(self.base_url)
        self.read_only = ReadOnlyUnbalancedClient(self.rest)

    def sync_auth_to_ws(self) -> None:
        self.ws.csrf_token = self.rest.csrf_token

    def close(self) -> None:
        self.rest.close()
