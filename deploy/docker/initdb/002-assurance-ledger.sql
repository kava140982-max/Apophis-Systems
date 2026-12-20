CREATE SCHEMA IF NOT EXISTS security;
CREATE SCHEMA IF NOT EXISTS recovery;

CREATE TABLE IF NOT EXISTS security.key_versions (
    key_id text NOT NULL,
    key_version integer NOT NULL,
    role text NOT NULL CHECK (role IN ('evidence-signing','audit-anchor-signing','manifest-signing','transport-auth','backup-wrap')),
    algorithm text NOT NULL,
    public_key bytea,
    status text NOT NULL CHECK (status IN ('requested','provisioned','active','retiring','retired','revoked')),
    kms_reference text NOT NULL UNIQUE,
    created_at timestamptz NOT NULL,
    activated_at timestamptz,
    retired_at timestamptz,
    revoked_at timestamptz,
    PRIMARY KEY (key_id, key_version)
);

CREATE TABLE IF NOT EXISTS audit.ledger_events (
    ledger_seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_id uuid NOT NULL UNIQUE,
    request_id uuid NOT NULL UNIQUE,
    run_id uuid NOT NULL,
    tenant_id text NOT NULL,
    event_type text NOT NULL,
    actor_id text NOT NULL,
    purpose text NOT NULL,
    payload_digest text NOT NULL CHECK (payload_digest ~ '^sha256:[0-9a-f]{64}$'),
    occurred_at timestamptz NOT NULL,
    observed_at timestamptz NOT NULL,
    prior_hash text NOT NULL,
    event_hash text NOT NULL UNIQUE CHECK (event_hash ~ '^sha256:[0-9a-f]{64}$'),
    key_id text NOT NULL,
    key_version integer NOT NULL,
    signature bytea NOT NULL,
    event_json jsonb NOT NULL,
    external_effect text NOT NULL CHECK (external_effect = 'none'),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS audit.ledger_checkpoints (
    checkpoint_seq bigint PRIMARY KEY,
    first_seq bigint NOT NULL,
    last_seq bigint NOT NULL,
    segment_hash text NOT NULL,
    prior_checkpoint_hash text NOT NULL,
    anchor_key_id text NOT NULL,
    anchor_key_version integer NOT NULL,
    anchor_signature bytea NOT NULL,
    anchored_at timestamptz NOT NULL,
    anchor_reference text NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS audit.append_requests (
    request_id uuid PRIMARY KEY,
    event_id uuid NOT NULL,
    request_digest text NOT NULL,
    state text NOT NULL CHECK (state IN ('received','committed','rejected')),
    ledger_seq bigint,
    created_at timestamptz NOT NULL DEFAULT now(),
    completed_at timestamptz
);

CREATE TABLE IF NOT EXISTS recovery.checkpoints (
    stream_id text PRIMARY KEY,
    last_committed_seq bigint NOT NULL,
    last_event_hash text NOT NULL,
    last_checkpoint_hash text NOT NULL,
    projection_version text NOT NULL,
    state text NOT NULL CHECK (state IN ('committed','replaying','quarantined')),
    updated_at timestamptz NOT NULL DEFAULT now()
);

REVOKE UPDATE, DELETE ON audit.ledger_events FROM PUBLIC;
REVOKE UPDATE, DELETE ON audit.ledger_checkpoints FROM PUBLIC;
