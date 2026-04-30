# unbalanced-client

A thin Python client for the Unraid **Unbalanced** plugin.

This project is intended to make Unbalanced easier to inspect, script, and eventually automate safely from Python, with a **dry-run-first** posture.

## Status

Early scaffold.

Current repo contents include:
- source-derived REST API documentation
- source-derived websocket topic and payload documentation
- an initial typed Python client skeleton
- basic planner helpers for dry-run-oriented workflows

This is **not** yet a production-ready scheduler or unattended mover.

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

## Current capabilities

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
- opening a websocket session
- sending initial scatter/gather planning commands

## Safety stance

This project is being built with conservative defaults:
- prefer read-only inspection first
- prefer dry-run planning before any transfer action
- do not silently mutate config
- do not enable unattended move/copy flows yet
- require explicit operator intent before execution-oriented helpers mature

## Repository layout

- `docs/rest-api-derived.md` — human-readable derived REST reference
- `docs/ws-topics-derived.md` — human-readable derived websocket reference
- `docs/openapi-unbalanced-derived.yaml` — first-cut OpenAPI document for REST routes
- `src/unbalanced_client/` — Python package
- `tests/` — reserved for integration and contract tests

## Installation

Project packaging is scaffolded with `pyproject.toml`.

Dependencies currently include:
- `httpx`
- `pydantic`
- `websockets`

## Development focus

Near-term priorities:
1. complete model fidelity for remaining payload variants
2. add real dry-run integration tests against a live Unbalanced instance
3. add safer higher-level planning helpers
4. document operational guardrails before execution helpers expand
5. add reporting and scheduling layers later

## Source basis

The derived docs and models in this repo were built from source inspection of the Unbalanced project rather than guessed from the web UI alone. That includes backend handlers, domain structs, and frontend transport usage.

## Warning

If you point this client at a live Unbalanced instance, treat websocket execution topics as potentially destructive unless you are intentionally staying in dry-run mode and understand the server’s current configuration.
