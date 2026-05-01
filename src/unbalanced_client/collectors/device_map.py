from __future__ import annotations

from dataclasses import dataclass

from ..models import Disk
from .smart import SmartScanEntry, SmartSnapshot


@dataclass(slots=True)
class DeviceMapping:
    disk_name: str
    disk_path: str
    disk_device: str
    serial: str | None
    smart_device_path: str | None
    smart_device_type: str | None
    matched_by: str | None


class DeviceMapper:
    def map_disk(self, disk: Disk, scan_entries: list[SmartScanEntry], smart_snapshots: list[SmartSnapshot] | None = None) -> DeviceMapping:
        smart_snapshots = smart_snapshots or []

        for snap in smart_snapshots:
            if disk.serial and snap.device.serial and disk.serial == snap.device.serial:
                return DeviceMapping(
                    disk_name=disk.name,
                    disk_path=disk.path,
                    disk_device=disk.device,
                    serial=disk.serial,
                    smart_device_path=snap.device.device_path,
                    smart_device_type=snap.device.device_type,
                    matched_by="serial",
                )

        for entry in scan_entries:
            if disk.device and entry.name == disk.device:
                return DeviceMapping(
                    disk_name=disk.name,
                    disk_path=disk.path,
                    disk_device=disk.device,
                    serial=disk.serial,
                    smart_device_path=entry.name,
                    smart_device_type=entry.type,
                    matched_by="device",
                )

        for entry in scan_entries:
            if disk.path and disk.path == entry.name:
                return DeviceMapping(
                    disk_name=disk.name,
                    disk_path=disk.path,
                    disk_device=disk.device,
                    serial=disk.serial,
                    smart_device_path=entry.name,
                    smart_device_type=entry.type,
                    matched_by="path",
                )

        return DeviceMapping(
            disk_name=disk.name,
            disk_path=disk.path,
            disk_device=disk.device,
            serial=disk.serial,
            smart_device_path=None,
            smart_device_type=None,
            matched_by=None,
        )
