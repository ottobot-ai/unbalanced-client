# Disk health scoring

## Goal

The scheduler should avoid treating free space as the only signal. A disk can be spacious and still be a poor write target.

The scoring model in `src/unbalanced_client/health.py` is intentionally conservative.

## Disk roles

The advisor now distinguishes between disk roles:

- `array_data`
- `parity`
- `cache`
- `unknown`

This matters because not every disk should be treated as a write target.

## Output classes

- `healthy` — preferred target for new writes
- `warning` — usable, but not ideal
- `avoid_target` — do not place new data here unless a human explicitly overrides
- `evacuate_candidate` — strong sign that we should stop targeting it and consider moving data away over time

The assessment also distinguishes:
- `eligible_for_new_writes`
- `should_be_move_target`

Those are intentionally not identical.

## Role-aware policy

### Parity
- never a move target
- never part of rebalance candidate scoring as destination capacity
- health is still important because array-wide safety depends on it

Moving files across array data disks does **not** require a parity rebuild, but it **does** update parity during the transfer. That means rebalance work should be suppressed during parity check/rebuild/degraded states.

### Cache
- excluded from standard rebalance targeting by default
- should be managed by separate share/cache policy later
- may be eligible only with explicit policy support in a later phase

### Array data disks
- normal rebalance source/target candidates
- scored by health and reserve margin

## Current scoring inputs

- disk role
- array state (`parity_check_running`, `rebuild_running`, `degraded`, `sync_errors`)
- SMART overall pass/fail
- current pending sectors
- offline uncorrectable sectors
- reported uncorrectable errors
- reallocated sectors
- temperature
- UDMA CRC error trend delta
- power-on hours
- free-space / reserve margin
- writable state
- disk status from Unbalanced/Unraid view

## Initial heuristics

These are version-1 rules, not final truth.

Critical signals:
- SMART overall failure
- pending sectors > 0
- offline uncorrectable > 0
- non-writable state
- reserve margin below policy minimum (array data disks)
- rapidly rising CRC errors
- rebuild active
- degraded array

Warning signals:
- parity check active
- sync/parity errors present
- non-zero reallocated sectors
- high temperature
- very full disk
- high power-on hours
- non-nominal but not clearly failed status

## Important nuance

Not all metrics mean the same thing:

- rising `UDMA CRC` often points to cabling/backplane issues rather than platter failure
- high temperature may be workload or airflow related rather than permanent damage
- old disks are not automatically bad disks
- parity health affects whether rebalancing should happen at all, even though parity is never a target disk

That is why the system records:
- a numeric score
- a classification
- explicit reasons

The scheduler should be explainable.

## Why Postgres helps

Point-in-time SMART values are less useful than trends. Postgres lets us keep:
- raw SMART snapshots
- derived health assessments
- capacity history
- scheduler decisions

This makes it possible to answer:
- Is disk4 getting hotter over time?
- Are CRC errors stable or rising?
- Why did the advisor stop recommending disk7?
- When did a disk move from warning to avoid_target?
