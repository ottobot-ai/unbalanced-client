from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class SmartScanEntry:
    name: str
    info_name: str | None = None
    type: str | None = None
    protocol: str | None = None


@dataclass(slots=True)
class SmartDevice:
    device_path: str
    device_type: str | None = None
    serial: str | None = None
    model_name: str | None = None
    temperature_c: float | None = None
    power_on_hours: int | None = None
    reallocated_sectors: int | None = None
    current_pending_sectors: int | None = None
    offline_uncorrectable: int | None = None
    udma_crc_errors: int | None = None
    reported_uncorrect: int | None = None
    smart_passed: bool | None = None
    rotation_rate: int | None = None
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class SmartSnapshot:
    device: SmartDevice
    raw: dict[str, Any]


class SmartCollector:
    def __init__(self, smartctl_bin: str = "smartctl"):
        self.smartctl_bin = smartctl_bin

    def scan(self) -> list[SmartScanEntry]:
        payload = self._run_json([self.smartctl_bin, "--scan-open", "--json"])
        devices = payload.get("devices", [])
        out: list[SmartScanEntry] = []
        for item in devices:
            out.append(
                SmartScanEntry(
                    name=item.get("name", ""),
                    info_name=item.get("info_name"),
                    type=item.get("type"),
                    protocol=item.get("protocol"),
                )
            )
        return out

    def collect_device(self, device_path: str, device_type: str | None = None) -> SmartSnapshot:
        cmd = [self.smartctl_bin, "--json", "-a"]
        if device_type:
            cmd.extend(["-d", device_type])
        cmd.append(device_path)
        raw = self._run_json(cmd)
        device = SmartDevice(
            device_path=device_path,
            device_type=device_type or self._nested(raw, "device", "type"),
            serial=self._nested(raw, "serial_number"),
            model_name=self._nested(raw, "model_name") or self._nested(raw, "model_family"),
            temperature_c=self._extract_temperature(raw),
            power_on_hours=self._nested(raw, "power_on_time", "hours"),
            reallocated_sectors=self._ata_attribute(raw, 5),
            current_pending_sectors=self._ata_attribute(raw, 197),
            offline_uncorrectable=self._ata_attribute(raw, 198),
            udma_crc_errors=self._ata_attribute(raw, 199),
            reported_uncorrect=self._ata_attribute(raw, 187),
            smart_passed=self._nested(raw, "smart_status", "passed"),
            rotation_rate=self._nested(raw, "rotation_rate"),
            extra={
                "protocol": self._nested(raw, "device", "protocol"),
                "nvme_smart_health_information_log": raw.get("nvme_smart_health_information_log"),
            },
        )
        return SmartSnapshot(device=device, raw=raw)

    def _run_json(self, cmd: list[str]) -> dict[str, Any]:
        proc = subprocess.run(cmd, check=True, capture_output=True, text=True)
        return json.loads(proc.stdout)

    def _ata_attribute(self, raw: dict[str, Any], attr_id: int) -> int | None:
        table = self._nested(raw, "ata_smart_attributes", "table") or []
        for item in table:
            if item.get("id") == attr_id:
                raw_value = item.get("raw", {}).get("value")
                if raw_value is None:
                    return None
                try:
                    return int(raw_value)
                except (TypeError, ValueError):
                    return None
        return None

    def _extract_temperature(self, raw: dict[str, Any]) -> float | None:
        for path in [
            ("temperature", "current"),
            ("nvme_smart_health_information_log", "temperature"),
        ]:
            value = self._nested(raw, *path)
            if value is not None:
                try:
                    return float(value)
                except (TypeError, ValueError):
                    return None
        return None

    def _nested(self, data: dict[str, Any], *keys: str) -> Any:
        cur: Any = data
        for key in keys:
            if not isinstance(cur, dict):
                return None
            cur = cur.get(key)
            if cur is None:
                return None
        return cur
