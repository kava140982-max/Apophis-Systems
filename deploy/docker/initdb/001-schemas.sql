CREATE SCHEMA IF NOT EXISTS envelopes;
CREATE SCHEMA IF NOT EXISTS ontology;
CREATE SCHEMA IF NOT EXISTS replay;
CREATE SCHEMA IF NOT EXISTS audit;
CREATE TABLE IF NOT EXISTS audit.events (event_id text PRIMARY KEY, payload_digest text NOT NULL, event_json jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now());
