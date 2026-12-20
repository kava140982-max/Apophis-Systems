from __future__ import annotations

"""Bounded, fail-closed trust-chain primitives.

This module is deliberately local and simulation-only. It does not authorize a
real actuator or network side effect. Cryptographic success means only that a
known local key authenticated bytes; it is not a certification claim.
"""

import base64
import hashlib
import json
import os
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from threading import RLock

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

MAX_ENVELOPE_BYTES = 256 * 1024
MAX_PAYLOAD_BYTES = 128 * 1024
MAX_QUEUE_ITEMS = 1024
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def _utc(value: datetime | None = None) -> datetime:
    return (value or datetime.now(timezone.utc)).astimezone(timezone.utc)


def safe_path(root: Path, candidate: str) -> Path:
    """Resolve a path below root, rejecting traversal and symlink escapes."""
    if not isinstance(candidate, str) or not candidate or "\x00" in candidate:
        raise ValueError("invalid_path")
    base = root.resolve(strict=True)
    raw_target = base / candidate
    current = base
    for part in raw_target.relative_to(base).parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("symlink_not_allowed")
    target = raw_target.resolve(strict=False)
    try:
        target.relative_to(base)
    except ValueError as exc:
        raise ValueError("path_traversal") from exc
    return target


def bounded_json(raw: bytes, *, max_bytes: int = MAX_ENVELOPE_BYTES, max_depth: int = 12, max_items: int = 4096) -> Any:
    if not isinstance(raw, (bytes, bytearray)) or len(raw) > max_bytes:
        raise ValueError("input_too_large")
    try:
        value = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError("invalid_json") from exc

    def walk(item: Any, depth: int = 0) -> int:
        if depth > max_depth:
            raise ValueError("nesting_limit")
        if isinstance(item, dict):
            count = 0
            for key, child in item.items():
                if not isinstance(key, str) or len(key) > 256:
                    raise ValueError("invalid_key")
                count += 1 + walk(child, depth + 1)
        elif isinstance(item, list):
            count = 0
            for child in item:
                count += 1 + walk(child, depth + 1)
        else:
            count = 1
        if count > max_items:
            raise ValueError("item_limit")
        return count

    walk(value)
    return value


@dataclass(frozen=True)
class KeyRecord:
    key_id: str
    public_key_b64: str
    status: str
    created_at: str
    retired_at: str | None = None


class KeyRing:
    """In-process key registry with explicit rotation and revocation."""

    def __init__(self) -> None:
        self._private: dict[str, Ed25519PrivateKey] = {}
        self._records: dict[str, KeyRecord] = {}

    def create(self, key_id: str | None = None) -> KeyRecord:
        key_id = key_id or "key-" + secrets.token_hex(8)
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", key_id) or key_id in self._records:
            raise ValueError("invalid_or_duplicate_key_id")
        private = Ed25519PrivateKey.generate()
        public = private.public_key().public_bytes_raw()
        record = KeyRecord(key_id, base64.b64encode(public).decode("ascii"), "active", _utc().isoformat())
        self._private[key_id] = private
        self._records[key_id] = record
        return record

    def rotate(self, key_id: str | None = None) -> KeyRecord:
        return self.create(key_id)

    def revoke(self, key_id: str) -> None:
        record = self._records.get(key_id)
        if not record:
            raise KeyError("unknown_key")
        self._records[key_id] = KeyRecord(record.key_id, record.public_key_b64, "revoked", record.created_at, _utc().isoformat())

    def sign(self, key_id: str, body: bytes) -> str:
        if self._records.get(key_id, None) is None or self._records[key_id].status != "active":
            raise ValueError("key_not_active")
        return base64.b64encode(self._private[key_id].sign(body)).decode("ascii")

    def verify(self, key_id: str, body: bytes, signature_b64: str) -> bool:
        record = self._records.get(key_id)
        if not record or record.status != "active":
            return False
        try:
            public = Ed25519PublicKey.from_public_bytes(base64.b64decode(record.public_key_b64, validate=True))
            public.verify(base64.b64decode(signature_b64, validate=True), body)
            return True
        except (InvalidSignature, ValueError, TypeError):
            return False

    def records(self) -> list[dict[str, Any]]:
        return [record.__dict__.copy() for record in self._records.values()]


def sign_evidence(envelope: dict[str, Any], keyring: KeyRing, key_id: str) -> dict[str, Any]:
    result = json.loads(json.dumps(envelope))
    payload = result.get("payload")
    payload_size = len(canonical_bytes(payload))
    if payload_size > MAX_PAYLOAD_BYTES:
        raise ValueError("payload_too_large")
    result["payload_digest"] = digest(payload)
    result["signature_algorithm"] = "Ed25519"
    result["key_id"] = key_id
    unsigned = {k: v for k, v in result.items() if k != "signature"}
    result["signature"] = keyring.sign(key_id, canonical_bytes(unsigned))
    return result


def verify_evidence(envelope: dict[str, Any], keyring: KeyRing, *, seen_nonces: set[str] | None = None, prior_sequence: int | None = None) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(envelope, dict):
        return {"accepted": False, "disposition": "quarantined", "errors": ["invalid_envelope_type"], "external_effect": "none"}
    try:
        if len(canonical_bytes(envelope)) > MAX_ENVELOPE_BYTES:
            errors.append("envelope_too_large")
    except (TypeError, ValueError, OverflowError):
        errors.append("envelope_not_canonicalizable")
    if envelope.get("schema") != "apophis.ingestion-envelope/v1":
        errors.append("unsupported_schema")
    payload = envelope.get("payload")
    try:
        payload_size = len(canonical_bytes(payload))
    except (TypeError, ValueError, OverflowError):
        payload_size = MAX_PAYLOAD_BYTES + 1
    if "payload" not in envelope or payload_size > MAX_PAYLOAD_BYTES:
        errors.append("payload_missing_or_too_large")
    elif envelope.get("payload_digest") != digest(payload):
        errors.append("payload_digest_mismatch")
    nonce = envelope.get("nonce")
    sequence = envelope.get("source_sequence")
    if not isinstance(nonce, str) or not nonce:
        errors.append("nonce_required")
    elif seen_nonces is not None and nonce in seen_nonces:
        errors.append("nonce_replay")
    if not isinstance(sequence, int) or isinstance(sequence, bool) or sequence < 0:
        errors.append("sequence_required")
    elif prior_sequence is not None and sequence <= prior_sequence:
        errors.append("sequence_replay_or_regression")
    if envelope.get("signature_algorithm") != "Ed25519":
        errors.append("signature_algorithm_required")
    try:
        unsigned = canonical_bytes({k: v for k, v in envelope.items() if k != "signature"})
    except (TypeError, ValueError, OverflowError):
        unsigned = b""
        errors.append("envelope_not_canonicalizable")
    if not keyring.verify(str(envelope.get("key_id", "")), unsigned, str(envelope.get("signature", ""))):
        errors.append("signature_invalid")
    return {"accepted": not errors, "disposition": "accepted" if not errors else "quarantined", "errors": sorted(set(errors)), "external_effect": "none"}


@dataclass(frozen=True)
class Approval:
    approval_id: str
    actor: str
    purpose: str
    payload_hash: str
    expires_at: str
    consumed: bool = False


class ApprovalLedger:
    """Proposal -> approval -> execution state machine; execution is simulation-only."""

    def __init__(self) -> None:
        self._proposals: dict[str, dict[str, Any]] = {}
        self._approvals: dict[str, Approval] = {}
        self._lock = RLock()

    def propose(self, action_id: str, capability: str, actor: str, purpose: str, payload: Any) -> dict[str, Any]:
        with self._lock:
            if not action_id or not capability or not actor or not purpose:
                raise ValueError("proposal_fields_required")
            if action_id in self._proposals:
                raise ValueError("duplicate_action_id")
            proposal = {"action_id": action_id, "capability": capability, "actor": actor, "purpose": purpose, "payload_hash": digest(payload), "state": "proposed"}
            self._proposals[action_id] = proposal
            return proposal.copy()

    def approve(self, action_id: str, approver: str, *, ttl_seconds: int = 300) -> Approval:
        with self._lock:
            proposal = self._proposals.get(action_id)
            if not proposal or proposal["state"] != "proposed":
                raise ValueError("proposal_not_approvable")
            if approver == proposal["actor"]:
                raise ValueError("separation_of_duties_violation")
            if not isinstance(ttl_seconds, int) or not 1 <= ttl_seconds <= 3600:
                raise ValueError("invalid_approval_ttl")
            approval = Approval("approval-" + secrets.token_hex(8), approver, proposal["purpose"], proposal["payload_hash"], (_utc() + timedelta(seconds=ttl_seconds)).isoformat())
            self._approvals[action_id] = approval
            self._proposals[action_id]["state"] = "approved"
            return approval

    def consume(self, action_id: str, payload: Any, *, now: datetime | None = None) -> dict[str, Any]:
        with self._lock:
            proposal = self._proposals.get(action_id)
            approval = self._approvals.get(action_id)
            if not proposal or not approval or proposal["state"] != "approved":
                return {"accepted": False, "reason": "approval_missing", "external_effect": "none"}
            if approval.consumed or _utc(now) >= datetime.fromisoformat(approval.expires_at):
                return {"accepted": False, "reason": "approval_expired_or_reused", "external_effect": "none"}
            if digest(payload) != approval.payload_hash:
                return {"accepted": False, "reason": "payload_binding_mismatch", "external_effect": "none"}
            self._approvals[action_id] = Approval(approval.approval_id, approval.actor, approval.purpose, approval.payload_hash, approval.expires_at, True)
            proposal["state"] = "consumed"
            return {"accepted": True, "state": "simulated_execution_only", "operational_effect": "none", "external_effect": "none"}


class AuditChain:
    def __init__(self) -> None:
        self._events: list[dict[str, Any]] = []

    def append(self, event: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(event, dict) or not event.get("event_id"):
            raise ValueError("audit_event_invalid")
        if any(item.get("event", {}).get("event_id") == event["event_id"] for item in self._events):
            raise ValueError("duplicate_event_id")
        if not self.verify():
            raise ValueError("audit_chain_tampered")
        record = {"event": json.loads(json.dumps(event)), "prior_hash": self._events[-1]["hash"] if self._events else "0" * 64}
        record["hash"] = digest(record)
        self._events.append(record)
        return json.loads(json.dumps(record))

    def verify(self) -> bool:
        prior = "0" * 64
        for record in self._events:
            if record.get("prior_hash") != prior or record.get("hash") != digest({"event": record.get("event"), "prior_hash": prior}):
                return False
            prior = record["hash"]
        return True

    def export(self) -> list[dict[str, Any]]:
        return json.loads(json.dumps(self._events))
