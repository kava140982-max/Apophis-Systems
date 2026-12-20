PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS key_versions (
    key_id TEXT NOT NULL,
    key_version INTEGER NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('evidence-signing','audit-anchor-signing','manifest-signing','transport-auth','backup-wrap')),
    algorithm TEXT NOT NULL,
    public_key_b64 TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('requested','provisioned','active','retiring','retired','revoked')),
    kms_reference TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    activated_at TEXT,
    retired_at TEXT,
    revoked_at TEXT,
    PRIMARY KEY (key_id, key_version)
);

CREATE TABLE IF NOT EXISTS ledger_events (
    ledger_seq INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL UNIQUE,
    request_id TEXT NOT NULL UNIQUE,
    run_id TEXT NOT NULL,
    tenant_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    purpose TEXT NOT NULL,
    payload_digest TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    prior_hash TEXT NOT NULL,
    event_hash TEXT NOT NULL UNIQUE,
    key_id TEXT NOT NULL,
    key_version INTEGER NOT NULL,
    signature_b64 TEXT NOT NULL,
    event_json TEXT NOT NULL,
    external_effect TEXT NOT NULL CHECK (external_effect = 'none'),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ledger_checkpoints (
    checkpoint_seq INTEGER PRIMARY KEY,
    first_seq INTEGER NOT NULL,
    last_seq INTEGER NOT NULL,
    segment_hash TEXT NOT NULL,
    prior_checkpoint_hash TEXT NOT NULL,
    anchor_key_id TEXT NOT NULL,
    anchor_key_version INTEGER NOT NULL,
    anchor_signature_b64 TEXT NOT NULL,
    anchored_at TEXT NOT NULL,
    anchor_reference TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS append_requests (
    request_id TEXT PRIMARY KEY,
    request_digest TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('received','committed','rejected')),
    ledger_seq INTEGER,
    created_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS recovery_checkpoints (
    stream_id TEXT PRIMARY KEY,
    last_committed_seq INTEGER NOT NULL,
    last_event_hash TEXT NOT NULL,
    last_checkpoint_hash TEXT NOT NULL,
    projection_version TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('committed','replaying','quarantined')),
    updated_at TEXT NOT NULL
);

CREATE TRIGGER IF NOT EXISTS ledger_events_no_update
BEFORE UPDATE ON ledger_events
BEGIN
    SELECT RAISE(ABORT, 'append_only_update_forbidden');
END;

CREATE TRIGGER IF NOT EXISTS ledger_events_no_delete
BEFORE DELETE ON ledger_events
BEGIN
    SELECT RAISE(ABORT, 'append_only_delete_forbidden');
END;

CREATE TRIGGER IF NOT EXISTS checkpoints_no_update
BEFORE UPDATE ON ledger_checkpoints
BEGIN
    SELECT RAISE(ABORT, 'checkpoint_update_forbidden');
END;

CREATE TRIGGER IF NOT EXISTS checkpoints_no_delete
BEFORE DELETE ON ledger_checkpoints
BEGIN
    SELECT RAISE(ABORT, 'checkpoint_delete_forbidden');
END;
