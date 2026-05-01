# unbalanced-client

A thin Python client for the Unraid **Unbalanced** plugin.

This project is intended to make Unbalanced easier to inspect, script, and eventually automate safely from Python, with a **dry-run-first** posture.

## Status

Early scaffold with a usable **read-only** path.

Current repo contents include:
- source-derived REST API documentation
- source-derived websocket topic and payload documentation
- an initial typed Python client skeleton
- a read-only facade for safe inspection
- a status script for live probing
- a polling watcher for live progress observation
- a basic containerized observer service
- an initial disk health scoring model
- explicit parity/cache-aware policy rules
- an initial placement-policy module with health gating + weighted ranking
- collector scaffolding for SMART, Unraid array state, and disk/device mapping
- a Postgres-ready schema for historical metrics
- basic planner helpers for dry-run-oriented workflows
- a post-move verification checklist
- architecture notes for the future scheduler/advisor

This is **not** yet a production-ready scheduler or unattended mover.
It is now moving toward a Dockerized observer/advisor that can run on the Unraid server with persisted state.

For the current intended design, read the canonical spec:
- `docs/disk-balancer-spec.md`

## Why this exists

Unbalanced exposes a mix of:
- REST endpoints for config, state, history, tree browsing, and logs
- websocket messages for planning and transfer operations

That split makes ad hoc scripting possible, but awkward. This repo aims to provide:
- typed models for Unbalanced data structures
- a small REST client
- a small websocket client
- safe helper functions for plan-first workflows
- a foundation for later reporting and guarded automation

## Current read-only capabilities

The scaffold currently supports:
- reading auth status
- reading config
- reading state
- reading storage info
- reading current operation
- reading history
- browsing tree branches
- locating share paths across disks
- reading Unbalanced logs
- fetching a consolidated read-only snapshot
- rendering a human-readable status summary
- exporting the snapshot as JSON
- polling operation progress without mutating server state
- scoring disk health inputs into target-safety classes
- distinguishing array data, parity, cache, and unknown disk roles
- preventing parity disks from ever being normal move targets
- excluding cache from standard rebalance targets by default
- applying a health-threshold eligibility gate before weighted target ranking
- preparing for Postgres-backed historical storage

## Read-only usage

Run the status script against a live instance:

```bash
python3 scripts/read_status.py http://example-host:7090
```

Skip the log tail if desired:

```bash
python3 scripts/read_status.py http://example-host:7090 --no-logs
```

Emit machine-readable JSON:

```bash
python3 scripts/read_status.py http://example-host:7090 --format json
```

Watch progress in read-only mode:

```bash
python3 scripts/watch_status.py http://example-host:7090 --interval 60 --until-inactive
```

## Safety stance

This project is being built with conservative defaults:
- prefer read-only inspection first
- prefer dry-run planning before any transfer action
- do not silently mutate config
- do not enable unattended move/copy flows yet
- require explicit operator intent before execution-oriented helpers mature
- never treat parity disks as rebalance targets
- treat cache as a separate policy domain unless explicitly enabled later
- avoid rebalance recommendations during parity checks, rebuilds, or degraded array states
- apply hard health/space gates before any optimization or weighting

## Repository layout

- `docs/rest-api-derived.md` — human-readable derived REST reference
- `docs/ws-topics-derived.md` — human-readable derived websocket reference
- `docs/openapi-unbalanced-derived.yaml` — first-cut OpenAPI document for REST routes
- `src/unbalanced_client/` — Python package
- `scripts/read_status.py` — read-only CLI probe
- `scripts/watch_status.py` — read-only polling watcher
- `src/unbalanced_client/service*.py` — containerized observer service scaffold
- `src/unbalanced_client/health.py` — disk health model and scoring rules
- `src/unbalanced_client/policy.py` — placement eligibility and ranking policy
- `src/unbalanced_client/collectors/` — telemetry collectors and device mapping scaffolds
- `src/unbalanced_client/db.py` — database schema helper entrypoint
- `db/schema.sql` — Postgres schema for metrics and decisions
- `Dockerfile` — image build for Faraday/Unraid deployment
- `docker-compose.example.yml` — example persistent deployment config with optional Postgres
- `docs/disk-balancer-spec.md` — canonical product and architecture spec
- `docs/post-move-verification-checklist.md` — operator checklist after a run
- `docs/architecture.md` — product direction and staged architecture
- `docs/health-scoring.md` — scoring rationale
- `docs/placement-policy.md` — placement gating and ranking rules
- `docs/postgres.md` — Postgres integration plan
- `tests/` — reserved for integration and contract tests

## Installation

Project packaging is scaffolded with `pyproject.toml`.

Dependencies currently include:
- `httpx`
- `pydantic`
- `websockets`

## Development focus

Near-term priorities:
1. add real read-only integration tests against a live Unbalanced instance
2. collect and persist observer snapshots from the container service
3. ingest SMART and Unraid health signals into the scoring model
4. connect optional Scrutiny trend/history enrichment
5. write snapshots and assessments into Postgres
6. add safer higher-level planning helpers before execution expands

## Source basis

The derived docs and models in this repo were built from source inspection of the Unbalanced project rather than guessed from the web UI alone. That includes backend handlers, domain structs, and frontend transport usage.

## Warning

If you point this client at a live Unbalanced instance, treat websocket execution topics as potentially destructive unless you are intentionally staying in dry-run mode and understand the server’s current configuration.
