from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

from .models import AuthStatus, Branch, Config, History, Operation, State, Unraid


class UnbalancedRestClient:
    def __init__(self, base_url: str, *, timeout: float = 30.0):
        self.base_url = base_url.rstrip("/")
        self.api_base = f"{self.base_url}/api"
        self.csrf_token = ""
        self.http = httpx.Client(base_url=self.base_url, timeout=timeout)

    def close(self) -> None:
        self.http.close()

    def _headers(self) -> dict[str, str]:
        headers: dict[str, str] = {}
        if self.csrf_token:
            headers["X-CSRF-Token"] = self.csrf_token
        return headers

    def auth_status(self) -> AuthStatus:
        r = self.http.get(f"{self.api_base}/auth/status")
        r.raise_for_status()
        status = AuthStatus.model_validate(r.json())
        self.csrf_token = status.csrfToken or self.csrf_token
        return status

    def login(self, username: str, password: str) -> AuthStatus:
        r = self.http.post(f"{self.api_base}/auth/login", json={"username": username, "password": password})
        r.raise_for_status()
        status = AuthStatus.model_validate(r.json())
        self.csrf_token = status.csrfToken
        return status

    def logout(self) -> AuthStatus:
        r = self.http.post(f"{self.api_base}/auth/logout", headers=self._headers())
        r.raise_for_status()
        status = AuthStatus.model_validate(r.json())
        self.csrf_token = status.csrfToken
        return status

    def get_config(self) -> Config:
        r = self.http.get(f"{self.api_base}/config")
        r.raise_for_status()
        return Config.model_validate(r.json())

    def get_state(self) -> State:
        r = self.http.get(f"{self.api_base}/state")
        r.raise_for_status()
        return State.model_validate(r.json())

    def get_storage(self) -> Unraid:
        r = self.http.get(f"{self.api_base}/storage")
        r.raise_for_status()
        return Unraid.model_validate(r.json())

    def get_operation(self) -> Operation | None:
        r = self.http.get(f"{self.api_base}/operation")
        r.raise_for_status()
        payload = r.json()
        return None if payload is None else Operation.model_validate(payload)

    def get_history(self) -> History:
        r = self.http.get(f"{self.api_base}/history")
        r.raise_for_status()
        return History.model_validate(r.json())

    def get_tree(self, route: str, parent_id: str) -> Branch:
        encoded = quote(route, safe="")
        r = self.http.get(f"{self.api_base}/tree/{encoded}", params={"id": parent_id})
        r.raise_for_status()
        return Branch.model_validate(r.json())

    def locate(self, route: str) -> list[str]:
        encoded = quote(route, safe="")
        r = self.http.get(f"{self.api_base}/locate/{encoded}")
        r.raise_for_status()
        return list(r.json())

    def get_logs(self) -> list[str]:
        r = self.http.get(f"{self.api_base}/logs")
        r.raise_for_status()
        return list(r.json())

    def toggle_dry_run(self) -> bool:
        r = self.http.put(f"{self.api_base}/config/dryRun", headers=self._headers())
        r.raise_for_status()
        return bool(r.json())

    def set_notify_plan(self, value: int) -> Config:
        return self._put_json_model("/config/notifyPlan", value)

    def set_notify_transfer(self, value: int) -> Config:
        return self._put_json_model("/config/notifyTransfer", value)

    def set_reserved_space(self, amount: int, unit: str) -> Config:
        return self._put_json_model("/config/reservedSpace", {"amount": amount, "unit": unit})

    def set_rsync_args(self, flags: list[str]) -> Config:
        return self._put_json_model("/config/rsyncArgs", flags)

    def set_verbosity(self, value: int) -> Config:
        return self._put_json_model("/config/verbosity", value)

    def set_refresh_rate(self, value: int) -> Config:
        return self._put_json_model("/config/refreshRate", value)

    def _put_json_model(self, suffix: str, payload: Any) -> Config:
        r = self.http.put(f"{self.api_base}{suffix}", json=payload, headers=self._headers())
        r.raise_for_status()
        return Config.model_validate(r.json())
