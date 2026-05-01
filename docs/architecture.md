# Architecture

## Product direction

The target product is a Dockerized service that runs on the Unraid server and acts as a cautious observer/advisor for Unbalanced and, later, Unraid disk health.

Near-term posture:
- read-only polling
- persisted local snapshots
- dry-run-first planning support
- no unattended transfer execution

Longer-term posture:
- ingest SMART and Unraid state
- maintain historical health metrics
- score disks for write suitability
- recommend rebalance actions
- optionally execute approved plans later

## Major components

### 1. Unbalanced transport
- REST client
- websocket client
- typed models

### 2. Observer loop
- polls Unbalanced state on a fixed interval
- will ingest SMART and array-state telemetry alongside Unbalanced state
- stores timestamped snapshots to persistent volume
- emits logs suitable for Docker log collection

### 3. Telemetry collectors
The collector layer is now scaffolded for:
- SMART device snapshots
- Unraid/array-state inference
- disk/device mapping
- optional future Scrutiny enrichment

These collectors are intended to stay observation-only.

### 4. Persistence
Initial persistence can be simple file-based JSON snapshots on the Unraid array.

Why this is useful:
- cheap and portable
- easy to inspect manually
- survives container restarts
- enough to bootstrap history and reporting

Next persistence tier now scaffolded:
- Postgres schema for historical disk metrics, health assessments, and scheduler decisions

### 5. Health engine
The initial scoring model is now scaffolded.

Current intent:
- classify disks as `healthy`, `warning`, `avoid_target`, or `evacuate_candidate`
- distinguish disk roles: `array_data`, `parity`, `cache`, `unknown`
- retain both a numeric score and explicit reasons
- combine storage pressure with health risk rather than free-space alone
- never allow parity disks as move targets
- exclude cache from standard rebalance targets by default
- suppress rebalance targeting during parity check, rebuild/resync, or degraded-array conditions

Inputs should eventually include:
- SMART attributes over time
- array state
- parity/rebuild state
- disk temperatures
- read/write or I/O error signals
- free-space distribution

Outputs should include:
- health class
- health score
- explanatory reasons
- target eligibility for future move planning

### 6. Placement policy
The target-selection layer now follows a standard scheduling pattern:
1. hard eligibility gate
2. weighted ranking among safe candidates

Current policy direction:
- health threshold gate before any weighting
- hard post-move fill and reserve constraints
- weighted preference for healthy disks with good post-move fill, strong headroom, and larger capacity
- explainable output for why one disk outranked another

### 7. Scheduler / advisor (future)
Recommended progression:
1. observe only
2. recommend dry-run plans
3. score candidate plans
4. require operator approval
5. optionally allow guarded execution later
