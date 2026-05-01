# Postgres integration plan

## Why add Postgres

File-backed snapshots are a good bootstrap, but Postgres is the right long-term persistence layer for:
- SMART history
- capacity history
- health scoring history
- scheduler decision logs
- future dashboards and analysis

## Proposed deployment shape

Option A:
- run only the advisor container at first
- persist JSON snapshots to the Unraid array

Option B:
- run advisor + Postgres together via compose
- persist both the advisor data directory and Postgres volume to the Unraid array

## Minimal schema

See `db/schema.sql`.

Core tables:
- `disk` (now includes explicit `role`)
- `array_snapshot` (now includes parity-check/rebuild/degraded flags)
- `disk_capacity_snapshot`
- `disk_smart_snapshot`
- `disk_health_assessment` (now includes `should_be_move_target`)
- `scheduler_decision_log`

## Integration posture

Near-term:
- schema exists
- config accepts `POSTGRES_DSN`
- service can remain file-first until collectors mature

Next steps:
1. add migration/bootstrap logic
2. write observers into Postgres as well as JSON snapshots
3. store health assessments after each poll
4. store explicit disk roles and array-state gating signals
5. add query/report helpers for recent health state and score trends
