# Disk balancer advisor spec

## Summary

This project is evolving from a thin Python client for the Unraid **Unbalanced** plugin into a **health-aware disk balancer advisor**.

The intended product is a Dockerized service that runs on the Unraid host, watches Unbalanced, collects SMART and array telemetry, persists history, and recommends safer rebalance actions.

It is **not** intended to replace Unbalanced. Unbalanced remains the planning and transfer engine. This service adds:
- health-aware gating
- target ranking
- historical telemetry
- recommendation and audit layers
- a path toward guarded execution later

## Problem statement

Unbalanced is useful for:
- capacity visibility
- transfer progress
- scatter/gather planning
- move/copy execution

But Unbalanced alone is not enough to answer:
- Which disks are actually safe write targets?
- Should balancing be deferred because parity or the array is in a risky state?
- Is a disk roomy but unhealthy?
- Are errors trending worse over time?
- Which candidate destination is safest after the move completes?

A useful balancer must combine **space pressure** with **disk health** and **array safety state**.

## Product goals

1. Provide a safe, read-only observer for live Unbalanced state.
2. Collect disk-health and array-state telemetry without mutating host state.
3. Persist snapshots and assessments for trend analysis and auditability.
4. Score disks into actionable safety classes.
5. Recommend rebalance targets and candidate plans using hard safety gates first and ranking second.
6. Keep every recommendation explainable.
7. Use human review before any real execution in early versions.

## Non-goals for early versions

- unattended execution
- replacing Unbalanced planning logic
- acting as a generic Unraid management plane
- running SMART self-tests or any mutating disk operations
- moving cache-tier data as part of standard rebalance logic
- targeting parity disks for placement

## Core design principles

- **Read-only first**: observation before automation.
- **Dry-run first**: plan before move.
- **Health gates before optimization**: unsafe disks do not compete.
- **Explainability over magic**: decisions must include reasons.
- **Array safety over balance quality**: defer if parity/array state is risky.
- **Least privilege**: only the device and service access needed for observation.

## Data sources

### 1. Unbalanced
Used for:
- config
- storage state
- current operation
- operation history
- tree/locate operations
- planning and execution transport

Transport shape:
- REST API for reads/config
- WebSocket topics for planning and execution

### 2. SMART / NVMe telemetry
Used for:
- SMART overall pass/fail
- pending sectors
- offline uncorrectable sectors
- reported uncorrectables
- reallocated sectors
- temperature
- CRC error counts and deltas
- power-on hours

Collection approach:
- `smartctl --json`
- read-only subprocess calls from the container
- no tests or mutating SMART operations

### 3. Unraid array state
Used for:
- parity-check active
- rebuild/resync active
- degraded array state
- sync/parity errors
- disk role inference
- writable state and disk status

### 4. Historical storage
Used for:
- trend detection
- change attribution
- future dashboards
- audit logs for recommendations and execution decisions

Persistence tiers:
- file-backed JSON snapshots first
- Postgres for long-term history and decision logs

## Disk roles

The service must distinguish disk roles explicitly.

### `array_data`
Normal source and destination candidates for rebalance work.

### `parity`
Never a placement target.
Never a normal source for balancing.
Acts as a global safety constraint.

Important note:
Moving data between array disks does **not** require a parity rebuild, but parity **is updated during the move**, so parity state and parity workload remain safety gates.

### `cache`
Separate tier.
Excluded from standard rebalance targeting by default.
May be supported later with explicit share-tier policy.

### `unknown`
Handled conservatively until mapped confidently.

## Safety model

### Hard safety gates
The advisor must suppress or block recommendations when:
- parity check is active
- rebuild/resync is active
- array is degraded
- sync/parity errors suggest unsafe conditions
- destination disk is not writable
- destination disk is not `array_data`
- destination disk has critical health reasons
- destination disk lacks required reserve margin after the move
- destination disk would exceed hard post-move fill limits

### Execution posture by phase
- Phase 1-4: read-only and recommendation-only
- Phase 5: dry-run planning with operator review
- Phase 6: explicit human-approved execution
- Phase 7+: optional guarded automation only after extensive validation

## Health model

The health model should classify disks into:
- `healthy`
- `warning`
- `avoid_target`
- `evacuate_candidate`

Each assessment should produce:
- numeric score
- class
- eligibility flags
- explicit reasons
- raw/derived metrics used in the decision

### Initial scoring inputs
- SMART overall pass/fail
- pending sectors
- offline uncorrectable sectors
- reported uncorrectables
- reallocated sectors
- temperature
- UDMA CRC delta trend
- power-on hours
- free bytes / free fraction
- writable state
- disk status
- array state flags
- role

### Important nuances
- CRC growth may indicate cabling/backplane issues rather than media failure.
- High power-on hours are a warning signal, not a death sentence.
- High temperature may be workload or airflow related.
- A spacious disk can still be a bad target.
- A healthy disk can still be disqualified by unsafe array state.

## Placement policy

Placement uses a two-stage decision model.

### Stage 1: eligibility gate
A target must pass all hard rules before ranking.

Examples:
- role is `array_data`
- health class is allowed
- score exceeds threshold
- no critical health reasons
- enough free space for the move
- reserve margin preserved after move
- post-move fill remains below hard cap
- array state allows rebalance

### Stage 2: weighted ranking
Among eligible targets, rank using weighted signals such as:
- health score
- post-move fill closeness to preferred band
- post-move headroom
- total disk size
- recent churn penalty
- small-disk penalty

This keeps safety separate from optimization.

## Planner and scheduler model

This service should not invent transfer mechanics. It should orchestrate Unbalanced carefully.

### Expected planning flow
1. Observe current storage and operation state.
2. Collect SMART and array telemetry.
3. Build normalized disk inventory and role mapping.
4. Assess health per disk.
5. Filter and rank eligible targets.
6. Choose candidate source disks/folders using policy rules.
7. Ask Unbalanced for dry-run plans.
8. Score candidate plans.
9. Present recommendation with reasons.
10. Execute only with explicit operator approval.

### Source selection direction
Source selection remains future work, but the intended direction is:
- prefer crowded disks
- consider weaker-health disks as evacuation candidates
- work at folder/group granularity where helpful
- favor small, auditable batches over huge opaque moves

## Service architecture

### Runtime shape
A containerized advisor service running on the Unraid server.

Core runtime responsibilities:
- poll Unbalanced on an interval
- persist snapshots to `/data`
- optionally write to Postgres
- collect SMART telemetry when enabled
- infer array state and disk roles
- produce health assessments and target recommendations
- log clearly for operator review

### Main modules
- `rest.py`, `ws.py`, `models.py`, `topics.py` — Unbalanced transport
- `read_only.py`, `reporting.py` — safe observation and rendering
- `service.py`, `service_main.py`, `service_config.py` — observer runtime
- `collectors/` — SMART, Unraid state, device mapping
- `health.py` — health scoring
- `policy.py` — eligibility and ranking
- `persistence.py` — file-backed snapshot store
- `db.py`, `db/schema.sql` — Postgres integration path

## Persistence model

### File-backed snapshots
Required from the start because they are:
- simple
- restart-safe
- inspectable by hand
- good enough for early validation

### Postgres
Used for:
- disk inventory
- array snapshots
- capacity snapshots
- SMART snapshots
- health assessments
- scheduler decision logs

## Explainability requirements

Every recommendation should be traceable.

The system should be able to answer:
- Why was this disk rejected?
- Why did this disk outrank another?
- Why was balancing suppressed right now?
- When did a disk move from healthy to warning?
- Which metrics triggered `avoid_target` or `evacuate_candidate`?

## Deployment model

### Initial deployment
- one advisor container
- persistent `/data` mount on the array
- optional Postgres sidecar via compose
- SMART collection disabled by default until host/device access is configured intentionally

### Expected host integrations
- Unbalanced HTTP endpoint
- optional SMART device visibility
- optional Postgres
- optional future Scrutiny endpoint for trend enrichment

## Phased roadmap

### Phase 0 — foundation
- derived Unbalanced API docs
- thin Python client
- read-only snapshot + status tooling

### Phase 1 — observer
- polling watcher
- persisted snapshots
- containerized observer service

### Phase 2 — telemetry
- SMART collector
- Unraid array-state collector
- device mapping

### Phase 3 — health
- scoring model
- health classes
- stored assessments

### Phase 4 — policy
- placement eligibility rules
- weighted ranking
- recommendation output

### Phase 5 — planning
- source selection
- dry-run plan generation
- plan scoring and review output

### Phase 6 — guarded execution
- human-approved execution workflow
- explicit decision logging
- post-move verification hooks

### Phase 7 — optional automation
Only after repeated safe operation and explicit policy controls.

## What is already implemented

Implemented or scaffolded in the repo now:
- derived REST/WebSocket docs
- thin client transport
- read-only snapshot facade
- text + JSON status tooling
- polling watcher
- observer service scaffold
- file-backed snapshot persistence
- health scoring scaffold
- placement-policy scaffold
- telemetry collector scaffolds
- Postgres schema and config path

## What is still missing

High-value remaining work:
- connect collectors into the observer loop
- reliable disk identity mapping against live host devices
- persist SMART and health assessments into Postgres
- source-disk and folder selection logic
- dry-run plan parsing/evaluation
- recommendation rendering from real host telemetry
- explicit execution approval workflow
- integration tests against a real Unbalanced instance

## Success criteria for the next milestone

The next meaningful milestone is:
- container runs on Faraday/Unraid
- polls Unbalanced successfully
- collects SMART and array state in read-only mode
- writes snapshots and assessments to disk and optionally Postgres
- produces explainable recommended targets for a hypothetical move size
- does **not** execute moves automatically
