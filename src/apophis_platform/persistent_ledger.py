from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .assurance_hardening import KeyRing, canonical_bytes, digest

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "schemas" / "assurance-ledger-v1.sqlite.sql"
GENESIS = "genesis"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha(value: Any) -> str:
    return "sha256:" + digest(value)


class LedgerError(RuntimeError):
    pass


class LedgerConflict(LedgerError):
    pass


class RecoveryQuarantine(LedgerError):
    pass


class PersistentAuditLedger:
    """SQLite prototype for the PostgreSQL append-only ledger contract.

    SQLite is used only to make transaction, crash and recovery behavior
    executable in local CI. The PostgreSQL migration is the deployment model.
    """

    def __init__(self, db_path: str | Path = ":memory:", *, keyring: KeyRing | None = None, anchor_key_id: str = "audit-anchor-prototype") -> None:
        self.db_path = str(db_path)
        self.keys = keyring or KeyRing()
        self.anchor_key_id = anchor_key_id
        if not self.keys.records():
            self.keys.create(anchor_key_id)
        elif not any(item["key_id"] == anchor_key_id for item in self.keys.records()):
            self.keys.create(anchor_key_id)
        self.conn = sqlite3.connect(self.db_path, isolation_level=None, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.execute("PRAGMA busy_timeout = 5000")
        self.conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        self._register_key()

    def _register_key(self) -> None:
        record = next(item for item in self.keys.records() if item["key_id"] == self.anchor_key_id)
        self.conn.execute(
            """INSERT OR IGNORE INTO key_versions
               (key_id,key_version,role,algorithm,public_key_b64,status,kms_reference,created_at,activated_at)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (record["key_id"], 1, "audit-anchor-signing", "Ed25519", record["public_key_b64"], "active", "prototype:" + record["key_id"], record["created_at"], record["created_at"]),
        )

    def close(self) -> None:
        self.conn.close()

    def _last_event(self) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM ledger_events ORDER BY ledger_seq DESC LIMIT 1").fetchone()

    def _event_body(self, event: dict[str, Any], request_id: str, prior_hash: str) -> dict[str, Any]:
        required = {"event_id", "run_id", "tenant_id", "event_type", "actor_id", "purpose", "payload_digest", "occurred_at", "observed_at"}
        missing = sorted(required - event.keys())
        if missing:
            raise LedgerError("missing_event_fields:" + ",".join(missing))
        if event.get("external_effect", "none") != "none":
            raise LedgerError("external_effect_forbidden")
        body = {
            "schema": "apophis.audit-event/v2",
            "event_id": str(event["event_id"]),
            "request_id": request_id,
            "run_id": str(event["run_id"]),
            "tenant_id": str(event["tenant_id"]),
            "event_type": str(event["event_type"]),
            "actor_id": str(event["actor_id"]),
            "purpose": str(event["purpose"]),
            "payload_digest": str(event["payload_digest"]),
            "occurred_at": str(event["occurred_at"]),
            "observed_at": str(event["observed_at"]),
            "prior_hash": prior_hash,
            "external_effect": "none",
        }
        return body

    def append_event(self, event: dict[str, Any], *, request_id: str | None = None, failpoint: str | None = None) -> dict[str, Any]:
        request_id = request_id or str(uuid.uuid4())
        request_digest = sha(event)
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            existing_request = self.conn.execute("SELECT * FROM append_requests WHERE request_id = ?", (request_id,)).fetchone()
            if existing_request:
                if existing_request["request_digest"] != request_digest:
                    raise LedgerConflict("request_id_reused_with_different_payload")
                if existing_request["state"] == "committed":
                    row = self.conn.execute("SELECT event_json FROM ledger_events WHERE ledger_seq = ?", (existing_request["ledger_seq"],)).fetchone()
                    self.conn.execute("COMMIT")
                    return json.loads(row["event_json"])
                raise LedgerConflict("request_in_nonterminal_state")

            now = utc_now()
            self.conn.execute("INSERT INTO append_requests(request_id,request_digest,state,created_at) VALUES (?,?,?,?)", (request_id, request_digest, "received", now))
            previous = self._last_event()
            prior_hash = previous["event_hash"] if previous else GENESIS
            body = self._event_body(event, request_id, prior_hash)
            event_hash = sha(body)
            signature = self.keys.sign(self.anchor_key_id, canonical_bytes(body))
            stored = {**body, "event_hash": event_hash, "key_id": self.anchor_key_id, "key_version": 1, "signature_b64": signature, "created_at": now}
            cursor = self.conn.execute(
                """INSERT INTO ledger_events
                   (event_id,request_id,run_id,tenant_id,event_type,actor_id,purpose,payload_digest,occurred_at,observed_at,prior_hash,event_hash,key_id,key_version,signature_b64,event_json,external_effect,created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (body["event_id"], request_id, body["run_id"], body["tenant_id"], body["event_type"], body["actor_id"], body["purpose"], body["payload_digest"], body["occurred_at"], body["observed_at"], prior_hash, event_hash, self.anchor_key_id, 1, signature, json.dumps(stored, sort_keys=True), "none", now),
            )
            ledger_seq = cursor.lastrowid
            if failpoint == "before_commit":
                raise RuntimeError("simulated_process_abort_before_commit")
            self.conn.execute("UPDATE append_requests SET state='committed', ledger_seq=?, completed_at=? WHERE request_id=?", (ledger_seq, now, request_id))
            self.conn.execute("COMMIT")
            if failpoint == "after_commit_before_response":
                raise ConnectionError("simulated_response_loss_after_commit")
            return stored
        except BaseException:
            if self.conn.in_transaction:
                self.conn.execute("ROLLBACK")
            raise

    def create_checkpoint(self) -> dict[str, Any] | None:
        rows = self.conn.execute("SELECT * FROM ledger_events ORDER BY ledger_seq").fetchall()
        if not rows:
            return None
        last_checkpoint = self.conn.execute("SELECT * FROM ledger_checkpoints ORDER BY checkpoint_seq DESC LIMIT 1").fetchone()
        first_seq = (last_checkpoint["last_seq"] + 1) if last_checkpoint else rows[0]["ledger_seq"]
        segment = [row for row in rows if row["ledger_seq"] >= first_seq]
        if not segment:
            return dict(last_checkpoint) if last_checkpoint else None
        last = segment[-1]
        segment_body = {"schema": "apophis.audit-segment/v1", "first_seq": first_seq, "last_seq": last["ledger_seq"], "first_event_hash": segment[0]["event_hash"], "last_event_hash": last["event_hash"], "count": len(segment)}
        segment_hash = sha(segment_body)
        prior_checkpoint_hash = last_checkpoint["segment_hash"] if last_checkpoint else GENESIS
        anchor_body = {**segment_body, "segment_hash": segment_hash, "prior_checkpoint_hash": prior_checkpoint_hash}
        signature = self.keys.sign(self.anchor_key_id, canonical_bytes(anchor_body))
        anchor_reference = "prototype-anchor:" + str(last["ledger_seq"])
        self.conn.execute(
            "INSERT INTO ledger_checkpoints(checkpoint_seq,first_seq,last_seq,segment_hash,prior_checkpoint_hash,anchor_key_id,anchor_key_version,anchor_signature_b64,anchored_at,anchor_reference) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (last["ledger_seq"], first_seq, last["ledger_seq"], segment_hash, prior_checkpoint_hash, self.anchor_key_id, 1, signature, utc_now(), anchor_reference),
        )
        return {**anchor_body, "checkpoint_seq": last["ledger_seq"], "anchor_reference": anchor_reference}

    def verify_integrity(self) -> dict[str, Any]:
        rows = self.conn.execute("SELECT * FROM ledger_events ORDER BY ledger_seq").fetchall()
        prior = GENESIS
        errors: list[str] = []
        for row in rows:
            stored = json.loads(row["event_json"])
            body = {key: stored[key] for key in ("schema", "event_id", "request_id", "run_id", "tenant_id", "event_type", "actor_id", "purpose", "payload_digest", "occurred_at", "observed_at", "prior_hash", "external_effect")}
            if body["prior_hash"] != prior or sha(body) != stored["event_hash"] or not self.keys.verify(row["key_id"], canonical_bytes(body), row["signature_b64"]):
                errors.append(f"ledger_seq:{row['ledger_seq']}")
            prior = stored["event_hash"]
        checkpoints = self.conn.execute("SELECT * FROM ledger_checkpoints ORDER BY checkpoint_seq").fetchall()
        previous_checkpoint = GENESIS
        for checkpoint in checkpoints:
            if checkpoint["prior_checkpoint_hash"] != previous_checkpoint:
                errors.append(f"checkpoint_seq:{checkpoint['checkpoint_seq']}")
            segment_rows = [row for row in rows if checkpoint["first_seq"] <= row["ledger_seq"] <= checkpoint["last_seq"]]
            if len(segment_rows) != checkpoint["last_seq"] - checkpoint["first_seq"] + 1:
                errors.append(f"checkpoint_segment_gap:{checkpoint['checkpoint_seq']}")
            elif segment_rows:
                segment_body = {
                    "schema": "apophis.audit-segment/v1",
                    "first_seq": checkpoint["first_seq"],
                    "last_seq": checkpoint["last_seq"],
                    "first_event_hash": segment_rows[0]["event_hash"],
                    "last_event_hash": segment_rows[-1]["event_hash"],
                    "count": len(segment_rows),
                }
                anchor_body = {**segment_body, "segment_hash": checkpoint["segment_hash"], "prior_checkpoint_hash": checkpoint["prior_checkpoint_hash"]}
                if sha(segment_body) != checkpoint["segment_hash"] or not self.keys.verify(checkpoint["anchor_key_id"], canonical_bytes(anchor_body), checkpoint["anchor_signature_b64"]):
                    errors.append(f"checkpoint_anchor_invalid:{checkpoint['checkpoint_seq']}")
            previous_checkpoint = checkpoint["segment_hash"]
        return {"valid": not errors, "event_count": len(rows), "checkpoint_count": len(checkpoints), "errors": errors}

    def recover(self, *, stream_id: str = "audit", projection_version: str = "v1") -> dict[str, Any]:
        try:
            verification = self.verify_integrity()
            if not verification["valid"]:
                self.conn.execute("INSERT INTO recovery_checkpoints(stream_id,last_committed_seq,last_event_hash,last_checkpoint_hash,projection_version,state,updated_at) VALUES (?,?,?,?,?,?,?) ON CONFLICT(stream_id) DO UPDATE SET state='quarantined',updated_at=excluded.updated_at", (stream_id, 0, GENESIS, GENESIS, projection_version, "quarantined", utc_now()))
                raise RecoveryQuarantine("ledger_integrity_failed")
            last = self._last_event()
            checkpoint = self.conn.execute("SELECT * FROM ledger_checkpoints ORDER BY checkpoint_seq DESC LIMIT 1").fetchone()
            seq = last["ledger_seq"] if last else 0
            event_hash = last["event_hash"] if last else GENESIS
            checkpoint_hash = checkpoint["segment_hash"] if checkpoint else GENESIS
            self.conn.execute("INSERT INTO recovery_checkpoints(stream_id,last_committed_seq,last_event_hash,last_checkpoint_hash,projection_version,state,updated_at) VALUES (?,?,?,?,?,?,?) ON CONFLICT(stream_id) DO UPDATE SET last_committed_seq=excluded.last_committed_seq,last_event_hash=excluded.last_event_hash,last_checkpoint_hash=excluded.last_checkpoint_hash,projection_version=excluded.projection_version,state='committed',updated_at=excluded.updated_at", (stream_id, seq, event_hash, checkpoint_hash, projection_version, "committed", utc_now()))
            return {"state": "READY", "last_committed_seq": seq, "last_event_hash": event_hash, "verification": verification}
        except RecoveryQuarantine:
            raise

    def count_events(self) -> int:
        return int(self.conn.execute("SELECT COUNT(*) FROM ledger_events").fetchone()[0])

    def __enter__(self) -> "PersistentAuditLedger":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()
