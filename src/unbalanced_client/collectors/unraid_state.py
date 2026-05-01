from __future__ import annotations

from dataclasses import dataclass

from ..health import ArrayStateInput, DiskRole
from ..models import Disk, Unraid
from ..rest import UnbalancedRestClient


@dataclass(slots=True)
class UnraidArrayState:
    raw_state: Unraid
    array_state: ArrayStateInput


class UnraidStateCollector:
    def __init__(self, base_url: str):
        self.rest = UnbalancedRestClient(base_url)

    def collect(self) -> UnraidArrayState:
        unraid = self.rest.get_storage()
        array_state = ArrayStateInput(
            state=unraid.state,
            parity_check_running=self._parity_check_running(unraid),
            rebuild_running=self._rebuild_running(unraid),
            sync_errors=unraid.syncErrs,
            degraded=self._degraded(unraid),
        )
        return UnraidArrayState(raw_state=unraid, array_state=array_state)

    def infer_role(self, disk: Disk) -> DiskRole:
        disk_type = (disk.type or "").lower()
        disk_name = (disk.name or "").lower()
        if "parity" in disk_name or disk_type == "parity":
            return DiskRole.PARITY
        if "cache" in disk_name or disk_type == "cache":
            return DiskRole.CACHE
        if disk_name.startswith("disk"):
            return DiskRole.ARRAY_DATA
        return DiskRole.UNKNOWN

    def close(self) -> None:
        self.rest.close()

    def _parity_check_running(self, unraid: Unraid) -> bool:
        return unraid.resync > 0 and (unraid.state or "").upper() in {"STARTED", "SYNCING", "VALIDATING"}

    def _rebuild_running(self, unraid: Unraid) -> bool:
        state = (unraid.state or "").upper()
        return unraid.resync > 0 and state in {"REBUILDING", "RECONSTRUCTING"}

    def _degraded(self, unraid: Unraid) -> bool:
        state = (unraid.state or "").upper()
        if state in {"DEGRADED", "ERROR", "FAILED"}:
            return True
        return any((disk.status or "").upper() not in {"DISK_OK", "OK", "ACTIVE", "STARTED"} for disk in unraid.disks)
