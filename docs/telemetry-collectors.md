# Telemetry collectors

## Purpose

The advisor needs telemetry beyond Unbalanced alone.

Unbalanced is good for:
- disk free/used capacity
- current transfer activity
- planning/move state

It is not sufficient for:
- disk health gating
- parity/rebuild safety gating
- reliable disk-role detection
- trend-aware health decisions

## Current collector scaffolds

### `collectors/smart.py`
Wraps `smartctl --json` and is intended to provide read-only SMART snapshots.

Current scope:
- scan visible devices with `smartctl --scan-open --json`
- collect per-device SMART payloads
- extract a first pass of health-relevant fields

Current extracted fields include:
- serial
- model name
- temperature
- power-on hours
- reallocated sectors
- pending sectors
- offline uncorrectable
- UDMA CRC errors
- reported uncorrectables
- SMART overall status

### `collectors/unraid_state.py`
Uses Unbalanced storage state as the initial Unraid-array-state source.

Current scope:
- collect array/storage state
- infer parity-check/rebuild/degraded flags heuristically
- infer disk roles (`array_data`, `parity`, `cache`, `unknown`) from disk metadata

This is a first pass only. Later we may want a more authoritative Unraid-specific source.

### `collectors/device_map.py`
Maps disk inventory from Unbalanced/Unraid to SMART-visible devices.

Current match strategies:
1. serial
2. device path
3. mount path

## Safety posture

These collectors are intended to be **observation-only**.

That means:
- use read-only SMART queries
- do not trigger tests or mutate drive behavior
- keep telemetry collection separate from move execution
- prefer least-privilege container/device access where practical

## Runtime expectations

Likely requirements for SMART collection:
- `smartctl` installed in the container
- host disk device visibility
- potentially additional device/capability allowances depending on HBA/controller setup

## Planned next step

The next implementation step is to connect these collectors into the observer loop so each poll can produce:
- raw Unbalanced snapshot
- array state snapshot
- SMART snapshot(s)
- disk/device mapping
- normalized health inputs
- target-candidate set for policy evaluation
