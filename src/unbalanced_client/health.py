from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class DiskRole(StrEnum):
    ARRAY_DATA = "array_data"
    PARITY = "parity"
    CACHE = "cache"
    UNKNOWN = "unknown"


class DiskHealthClass(StrEnum):
    HEALTHY = "healthy"
    WARNING = "warning"
    AVOID_TARGET = "avoid_target"
    EVACUATE_CANDIDATE = "evacuate_candidate"


@dataclass(slots=True)
class HealthReason:
    code: str
    severity: str
    message: str
    value: float | int | str | None = None


@dataclass(slots=True)
class SmartAttributeSnapshot:
    name: str
    raw_value: int | float | str
    normalized_value: int | None = None
    worst_value: int | None = None
    threshold: int | None = None


@dataclass(slots=True)
class ArrayStateInput:
    state: str | None = None
    parity_check_running: bool = False
    rebuild_running: bool = False
    sync_errors: int | None = None
    degraded: bool = False


@dataclass(slots=True)
class DiskHealthInput:
    disk_name: str
    role: DiskRole = DiskRole.UNKNOWN
    serial: str | None = None
    temperature_c: float | None = None
    power_on_hours: int | None = None
    reallocated_sectors: int | None = None
    current_pending_sectors: int | None = None
    offline_uncorrectable: int | None = None
    udma_crc_errors: int | None = None
    reported_uncorrect: int | None = None
    smart_passed: bool | None = None
    array_device: bool = True
    array_writable: bool = True
    disk_status: str | None = None
    free_bytes: int | None = None
    total_bytes: int | None = None
    smart_attributes: list[SmartAttributeSnapshot] = field(default_factory=list)
    deltas: dict[str, int | float] = field(default_factory=dict)
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class DiskHealthAssessment:
    disk_name: str
    role: DiskRole
    score: int
    health_class: DiskHealthClass
    eligible_for_new_writes: bool
    should_be_move_target: bool
    reasons: list[HealthReason]
    metrics: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class HealthPolicy:
    warn_temp_c: float = 45.0
    critical_temp_c: float = 50.0
    min_free_fraction: float = 0.10
    max_fill_fraction: float = 0.90
    old_disk_power_on_hours: int = 50000
    crc_warn_delta: int = 10
    crc_critical_delta: int = 100
    exclude_cache_as_target_by_default: bool = True


class DiskHealthScorer:
    def __init__(self, policy: HealthPolicy | None = None):
        self.policy = policy or HealthPolicy()

    def assess(self, disk: DiskHealthInput, array_state: ArrayStateInput | None = None) -> DiskHealthAssessment:
        score = 100
        reasons: list[HealthReason] = []
        array_state = array_state or ArrayStateInput()

        def penalize(points: int, code: str, severity: str, message: str, value: Any = None) -> None:
            nonlocal score
            score = max(0, score - points)
            reasons.append(HealthReason(code=code, severity=severity, message=message, value=value))

        if disk.role == DiskRole.PARITY:
            reasons.append(HealthReason("parity_not_target", "info", "Parity disks must never be selected as move targets"))
        elif disk.role == DiskRole.CACHE and self.policy.exclude_cache_as_target_by_default:
            reasons.append(HealthReason("cache_excluded_default", "info", "Cache devices are excluded from normal rebalance targets by default"))

        if array_state.parity_check_running:
            reasons.append(HealthReason("parity_check_active", "warning", "Parity check is active; scheduler should avoid rebalancing now"))
        if array_state.rebuild_running:
            reasons.append(HealthReason("rebuild_active", "critical", "Parity rebuild/resync is active; scheduler should not schedule rebalance"))
        if array_state.degraded:
            reasons.append(HealthReason("array_degraded", "critical", "Array is degraded; scheduler should not schedule rebalance"))
        if array_state.sync_errors:
            reasons.append(HealthReason("sync_errors_present", "warning", "Array has reported sync/parity errors", array_state.sync_errors))

        if disk.smart_passed is False:
            penalize(45, "smart_failed", "critical", "SMART overall-health check did not pass")

        if disk.current_pending_sectors:
            points = 45 if disk.current_pending_sectors > 0 else 0
            if points:
                penalize(points, "pending_sectors", "critical", "Disk has pending sectors", disk.current_pending_sectors)

        if disk.offline_uncorrectable:
            points = 40 if disk.offline_uncorrectable > 0 else 0
            if points:
                penalize(points, "offline_uncorrectable", "critical", "Disk has offline uncorrectable sectors", disk.offline_uncorrectable)

        if disk.reported_uncorrect:
            points = 30 if disk.reported_uncorrect > 0 else 0
            if points:
                penalize(points, "reported_uncorrect", "critical", "Disk has reported uncorrectable errors", disk.reported_uncorrect)

        if disk.reallocated_sectors:
            if disk.reallocated_sectors >= 100:
                penalize(35, "reallocated_sectors_high", "critical", "Reallocated sector count is high", disk.reallocated_sectors)
            elif disk.reallocated_sectors > 0:
                penalize(15, "reallocated_sectors_nonzero", "warning", "Disk has reallocated sectors", disk.reallocated_sectors)

        if disk.temperature_c is not None:
            if disk.temperature_c >= self.policy.critical_temp_c:
                penalize(25, "temperature_critical", "critical", "Disk temperature is critically high", disk.temperature_c)
            elif disk.temperature_c >= self.policy.warn_temp_c:
                penalize(10, "temperature_warning", "warning", "Disk temperature is elevated", disk.temperature_c)

        crc_delta = int(disk.deltas.get("udma_crc_errors", 0) or 0)
        if crc_delta >= self.policy.crc_critical_delta:
            penalize(20, "crc_errors_rising_fast", "critical", "UDMA CRC errors are rising rapidly", crc_delta)
        elif crc_delta >= self.policy.crc_warn_delta:
            penalize(8, "crc_errors_rising", "warning", "UDMA CRC errors are rising", crc_delta)

        if disk.power_on_hours is not None and disk.power_on_hours >= self.policy.old_disk_power_on_hours:
            penalize(5, "disk_old", "warning", "Disk has high power-on hours", disk.power_on_hours)

        fill_fraction = None
        free_fraction = None
        if disk.free_bytes is not None and disk.total_bytes:
            used_fraction = 1 - (disk.free_bytes / disk.total_bytes)
            fill_fraction = used_fraction
            free_fraction = disk.free_bytes / disk.total_bytes
            if disk.role == DiskRole.ARRAY_DATA:
                if used_fraction >= self.policy.max_fill_fraction:
                    penalize(12, "disk_nearly_full", "warning", "Disk is too full to be a preferred target", round(used_fraction, 4))
                if free_fraction < self.policy.min_free_fraction:
                    penalize(18, "reserve_margin_low", "critical", "Disk does not retain enough reserve free space", round(free_fraction, 4))

        if disk.array_writable is False:
            penalize(30, "array_not_writable", "critical", "Disk is not currently writable")

        if disk.disk_status and disk.disk_status.upper() not in {"DISK_OK", "OK", "ACTIVE", "STARTED"}:
            penalize(20, "disk_status_not_ok", "warning", "Disk status is not nominal", disk.disk_status)

        health_class = self._classify(score, reasons)
        eligible_for_new_writes = self._eligible_for_new_writes(disk.role, health_class, reasons, array_state)
        should_be_move_target = self._should_be_move_target(disk.role, health_class, reasons, array_state)

        metrics = {
            "role": disk.role,
            "array_state": array_state.state,
            "parity_check_running": array_state.parity_check_running,
            "rebuild_running": array_state.rebuild_running,
            "degraded": array_state.degraded,
            "sync_errors": array_state.sync_errors,
            "temperature_c": disk.temperature_c,
            "power_on_hours": disk.power_on_hours,
            "reallocated_sectors": disk.reallocated_sectors,
            "current_pending_sectors": disk.current_pending_sectors,
            "offline_uncorrectable": disk.offline_uncorrectable,
            "udma_crc_errors": disk.udma_crc_errors,
            "udma_crc_errors_delta": crc_delta,
            "fill_fraction": fill_fraction,
            "free_fraction": free_fraction,
            "smart_passed": disk.smart_passed,
        }

        return DiskHealthAssessment(
            disk_name=disk.disk_name,
            role=disk.role,
            score=score,
            health_class=health_class,
            eligible_for_new_writes=eligible_for_new_writes,
            should_be_move_target=should_be_move_target,
            reasons=reasons,
            metrics=metrics,
        )

    def _classify(self, score: int, reasons: list[HealthReason]) -> DiskHealthClass:
        if any(r.code in {"pending_sectors", "offline_uncorrectable", "smart_failed"} for r in reasons):
            return DiskHealthClass.EVACUATE_CANDIDATE
        if any(r.severity == "critical" for r in reasons) or score < 55:
            return DiskHealthClass.AVOID_TARGET
        if score < 80 or any(r.severity == "warning" for r in reasons):
            return DiskHealthClass.WARNING
        return DiskHealthClass.HEALTHY

    def _eligible_for_new_writes(
        self,
        role: DiskRole,
        health_class: DiskHealthClass,
        reasons: list[HealthReason],
        array_state: ArrayStateInput,
    ) -> bool:
        if role == DiskRole.PARITY:
            return False
        if role == DiskRole.CACHE and self.policy.exclude_cache_as_target_by_default:
            return False
        if array_state.rebuild_running or array_state.degraded:
            return False
        if health_class in {DiskHealthClass.AVOID_TARGET, DiskHealthClass.EVACUATE_CANDIDATE}:
            return False
        if any(r.severity == "critical" for r in reasons):
            return False
        return True

    def _should_be_move_target(
        self,
        role: DiskRole,
        health_class: DiskHealthClass,
        reasons: list[HealthReason],
        array_state: ArrayStateInput,
    ) -> bool:
        if role != DiskRole.ARRAY_DATA:
            return False
        if array_state.parity_check_running or array_state.rebuild_running or array_state.degraded:
            return False
        if health_class in {DiskHealthClass.AVOID_TARGET, DiskHealthClass.EVACUATE_CANDIDATE}:
            return False
        if any(r.severity == "critical" for r in reasons):
            return False
        return True
