# Unbalanced websocket topics (derived from source)

Derived from:
- `daemon/common/common.go`
- `daemon/services/core/core.go`
- `daemon/services/core/*.go`
- `ui/src/state/unraid.tsx`
- `ui/src/types.tsx`

## Endpoint

- `ws://<host>/ws`
- or `wss://<host>/ws`

When auth is enabled, append `?csrf=<token>`.

## Envelope

All websocket messages use:

```json
{
  "topic": "scatter:plan:start",
  "payload": {}
}
```

## Command topics

### `scatter:plan:start`
Payload:

```json
{
  "source": "disk1/media/TV Shows",
  "targets": ["disk4"],
  "selected": ["Bones", "Justified"]
}
```

Backend type: `ScatterSetup`

### `scatter:move`
Payload: `Plan`

### `scatter:copy`
Payload: `Plan`

### `scatter:validate`
Payload: `Operation`

### `gather:plan:start`
Payload:

```json
{
  "selected": ["share/path1", "share/path2"]
}
```

Backend type: `GatherSetup`

### `gather:move`
Payload: `Plan`

### `remove:source`
Payload:

```json
{
  "operation": {"...": "Operation"},
  "command": {"...": "Command"}
}
```

### `replay`
Payload: `Operation`

### `stop`
Payload: empty string.

## Event topics

### `scatter:plan:started`
Payload: string

### `scatter:plan:progress`
Payload: string

### `scatter:plan:ended`
Payload: `Plan`

### `gather:plan:started`
Payload: string

### `gather:plan:progress`
Payload: string

### `gather:plan:ended`
Payload: `Plan`

### `transfer:started`
Payload: `Operation`

### `transfer:progress`
Payload: `Operation`

### `transfer:ended`
Payload: `State`

### `operation:error`
Payload: string

## Core object schemas used over websocket

### Plan
Fields:
- `started`
- `ended`
- `chosenFolders`
- `ownerIssue`
- `groupIssue`
- `folderIssue`
- `fileIssue`
- `vdisks`
- `target`
- `bytesToTransfer`

### VDisk
- `path`
- `currentFree`
- `plannedFree`
- `bin`
- `src`
- `dst`

### Bin
- `size`
- `items`
- `blocksUsed`

### Item
- `name`
- `size`
- `path`
- `location`
- `blocksUsed`

## Operational notes

- server accepts commands only when idle, except `stop`
- if busy, new commands are ignored server-side
- websocket broadcast appears single-connection oriented in current implementation
- a client should assume exclusive control while connected for operations

## Safety guidance for this client

- treat `scatter:move`, `scatter:copy`, `gather:move`, `remove:source`, and `replay` as privileged actions
- default SDK helpers should expose dry-run planning first
- execution helpers should require explicit opt-in
