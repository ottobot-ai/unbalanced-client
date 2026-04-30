# unbalanced-client

Thin Python client for the Unraid Unbalanced plugin.

Status: early scaffold.

This repo currently contains:
- a source-derived REST API spec
- a source-derived websocket topic/schema doc
- a typed Python client skeleton
- guardrails for dry-run-first automation

## Scope

This client is intended to:
- inspect Unbalanced state/config/history/tree
- connect to its websocket command channel
- support safe dry-run planning flows first

This client is **not** yet a production scheduler.

## Architecture

Unbalanced uses two transports:
- REST under `/api`
- websocket at `/ws`

Planning and execution are websocket-driven.

## Current safety stance

- default to read-only and dry-run
- do not auto-toggle config flags silently
- do not perform unattended move/copy operations yet
- prefer explicit human approval before execution commands

## Layout

- `docs/rest-api-derived.md` — human-readable REST spec
- `docs/ws-topics-derived.md` — human-readable websocket protocol doc
- `docs/openapi-unbalanced-derived.yaml` — first-cut OpenAPI for REST endpoints
- `src/unbalanced_client/` — Python package scaffold

## Next steps

1. finish exact model coverage for all websocket payload variants
2. add integration tests against a local target
3. add a dry-run planner helper
4. add a reporting layer and later a guarded scheduler
