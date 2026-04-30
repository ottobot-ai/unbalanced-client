# Unbalanced REST API (derived from source)

Derived from upstream source inspection, primarily:
- `daemon/services/server/server.go`
- `daemon/services/server/auth.go`
- `daemon/services/core/*.go`
- `daemon/domain/*.go`
- `ui/src/api/index.tsx`

Repo inspected: `jbrodriguez/unbalance`

## Base URLs

- REST base: `/api`
- Websocket: `/ws`

## Auth model

When auth is disabled:
- protected REST routes are effectively accessible
- mutating endpoints do not require CSRF
- websocket does not require authenticated session or csrf token

When auth is enabled:
- session cookie name: `unbalanced_session`
- mutating REST endpoints require header `X-CSRF-Token`
- websocket requires query param `csrf=<token>`
- websocket origin must match the server origin exactly
- login throttling: 5 failed attempts, then 5 minute lockout

## Endpoints

### GET `/api/auth/status`
Returns `AuthStatus`.

### POST `/api/auth/login`
Body:

```json
{
  "username": "admin",
  "password": "secret"
}
```

Returns `AuthStatus`.

### POST `/api/auth/setup`
Frontend sends:

```json
{
  "username": "admin",
  "password": "secret"
}
```

Backend only binds `password`; `username` is ignored server-side.

Returns `AuthStatus`.

### POST `/api/auth/logout`
No body.
Returns `AuthStatus`.

### GET `/api/config`
Returns `Config`.

### GET `/api/state`
Returns `State`.

### GET `/api/storage`
Returns `Unraid`.

### GET `/api/operation`
Returns `Operation | null`.

### GET `/api/history`
Returns `History`.
Also updates `history.lastChecked` server-side.

### GET `/api/tree/:route?id=:id`
Returns `Branch`.

Notes:
- server parses `:route` as a URL path component
- server resolves it under `/mnt/<cleaned-route>`
- `id` becomes the `parent` id on returned nodes

### GET `/api/locate/:route`
Returns `string[]` of disk names.

Notes:
- server resolves under `/mnt/user/<cleaned-route>`
- checks each mounted disk for existence of that path

### GET `/api/logs`
Returns `string[]`.
Server tails last 100 lines of `/var/log/unbalanced.log`.

### PUT `/api/config/dryRun`
No request body.
Returns the new boolean dry-run value.

### PUT `/api/config/notifyPlan`
Body: raw JSON integer.
Returns `Config`.

### PUT `/api/config/notifyTransfer`
Body: raw JSON integer.
Returns `Config`.

### PUT `/api/config/reservedSpace`
Body:

```json
{
  "amount": 1,
  "unit": "Gb"
}
```

Returns `Config`.

### PUT `/api/config/rsyncArgs`
Body: raw JSON string array.
Returns `Config`.

### PUT `/api/config/verbosity`
Body: raw JSON integer.
Returns `Config`.

### PUT `/api/config/refreshRate`
Body: raw JSON integer.
Returns `Config`.

## Schemas

### Config
Public fields:
- `version`
- `dryRun`
- `notifyPlan`
- `notifyTransfer`
- `reservedAmount`
- `reservedUnit`
- `rsyncArgs`
- `verbosity`
- `refreshRate`
- `authEnabled`
- `authUsername`

### AuthStatus
Public fields:
- `enabled`
- `configured`
- `authenticated`
- `username`
- `csrfToken`

### State
Contains:
- `status`
- `unraid`
- `operation`
- `history`

`plan` is not part of the public REST state response.

### Unraid
Public fields:
- `numDisks`
- `numProtected`
- `synced`
- `syncErrs`
- `resync`
- `resyncPos`
- `state`
- `size`
- `free`
- `disks`

### Disk
Public fields:
- `id`
- `name`
- `path`
- `device`
- `type`
- `fsType`
- `free`
- `size`
- `serial`
- `status`

Internal `blocksTotal` and `blocksFree` are omitted from JSON.

### Operation
Public fields:
- `id`
- `opKind`
- `started`
- `finished`
- `bytesToTransfer`
- `bytesTransferred`
- `dryRun`
- `rsyncArgs`
- `rsyncStrArgs`
- `commands`
- `completed`
- `speed`
- `remaining`
- `deltaTransfer`
- `line`

### Command status values
- `0` complete
- `1` pending
- `2` flagged
- `3` stopped
- `4` source removal
- `5` in progress

### History
- `version`
- `lastChecked`
- `items`
- `order`

### Branch
- `nodes`
- `order`

Each node contains:
- `id`
- `label`
- `parent`
- `leaf`
- `dir`

## Important behavior notes

- planning is **not** initiated via REST endpoints
- planning/move/copy/validate/replay/stop are websocket commands
- REST is for config/state/history/tree/logs and related inspection
