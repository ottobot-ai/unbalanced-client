CREATE TABLE IF NOT EXISTS disk (
    id BIGSERIAL PRIMARY KEY,
    observed_name TEXT NOT NULL,
    serial TEXT,
    device_path TEXT,
    filesystem TEXT,
    role TEXT NOT NULL DEFAULT 'unknown',
    is_array_device BOOLEAN NOT NULL DEFAULT TRUE,
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (observed_name),
    UNIQUE (serial)
);

CREATE TABLE IF NOT EXISTS array_snapshot (
    id BIGSERIAL PRIMARY KEY,
    observed_at TIMESTAMPTZ NOT NULL,
    array_state TEXT,
    num_disks INTEGER,
    num_protected INTEGER,
    sync_errors INTEGER,
    parity_check_running BOOLEAN NOT NULL DEFAULT FALSE,
    rebuild_running BOOLEAN NOT NULL DEFAULT FALSE,
    degraded BOOLEAN NOT NULL DEFAULT FALSE,
    resync_position BIGINT,
    free_bytes BIGINT,
    size_bytes BIGINT,
    source TEXT NOT NULL DEFAULT 'unbalanced'
);

CREATE TABLE IF NOT EXISTS disk_capacity_snapshot (
    id BIGSERIAL PRIMARY KEY,
    disk_id BIGINT NOT NULL REFERENCES disk(id) ON DELETE CASCADE,
    observed_at TIMESTAMPTZ NOT NULL,
    status TEXT,
    free_bytes BIGINT,
    size_bytes BIGINT,
    used_fraction DOUBLE PRECISION,
    source TEXT NOT NULL DEFAULT 'unbalanced'
);

CREATE INDEX IF NOT EXISTS disk_capacity_snapshot_disk_time_idx
    ON disk_capacity_snapshot (disk_id, observed_at DESC);

CREATE TABLE IF NOT EXISTS disk_smart_snapshot (
    id BIGSERIAL PRIMARY KEY,
    disk_id BIGINT NOT NULL REFERENCES disk(id) ON DELETE CASCADE,
    observed_at TIMESTAMPTZ NOT NULL,
    smart_passed BOOLEAN,
    temperature_c DOUBLE PRECISION,
    power_on_hours BIGINT,
    reallocated_sectors BIGINT,
    current_pending_sectors BIGINT,
    offline_uncorrectable BIGINT,
    udma_crc_errors BIGINT,
    reported_uncorrect BIGINT,
    raw_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    source TEXT NOT NULL DEFAULT 'smartctl'
);

CREATE INDEX IF NOT EXISTS disk_smart_snapshot_disk_time_idx
    ON disk_smart_snapshot (disk_id, observed_at DESC);

CREATE TABLE IF NOT EXISTS disk_health_assessment (
    id BIGSERIAL PRIMARY KEY,
    disk_id BIGINT NOT NULL REFERENCES disk(id) ON DELETE CASCADE,
    observed_at TIMESTAMPTZ NOT NULL,
    score INTEGER NOT NULL,
    health_class TEXT NOT NULL,
    eligible_for_new_writes BOOLEAN NOT NULL,
    should_be_move_target BOOLEAN NOT NULL,
    reasons JSONB NOT NULL DEFAULT '[]'::jsonb,
    metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
    policy_version TEXT NOT NULL DEFAULT 'v1'
);

CREATE INDEX IF NOT EXISTS disk_health_assessment_disk_time_idx
    ON disk_health_assessment (disk_id, observed_at DESC);

CREATE TABLE IF NOT EXISTS scheduler_decision_log (
    id BIGSERIAL PRIMARY KEY,
    decided_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    decision_kind TEXT NOT NULL,
    summary TEXT NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    approved BOOLEAN,
    executed BOOLEAN,
    result TEXT
);
