from __future__ import annotations

import hashlib
import hmac
import json
import re
from datetime import datetime, timezone
from typing import Any

SUPPORTED_SCHEMA = "apophis.ingestion-envelope/v1"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_FORBIDDEN_PAYLOAD_KEYS = {
    "api_key", "credential", "external_action", "network_request", "password",
    "private_key", "secret", "target_selection", "tool_call", "token",
}


def canonical_bytes(value: dict[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def payload_digest(payload: Any) -> str:
    return hashlib.sha256(canonical_bytes({"payload": payload})).hexdigest()


def sign_envelope(envelope: dict[str, Any], key: str) -> str:
    body = {k: v for k, v in envelope.items() if k not in {"signature", "integrity"}}
    return hmac.new(key.encode("utf-8"), canonical_bytes(body), hashlib.sha256).hexdigest()


def _parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc) if parsed.tzinfo else None
    except ValueError:
        return None


def _contains_forbidden_key(value: Any) -> bool:
    if isinstance(value, dict):
        if any(str(key).lower() in _FORBIDDEN_PAYLOAD_KEYS for key in value):
            return True
        return any(_contains_forbidden_key(item) for item in value.values())
    if isinstance(value, list):
        return any(_contains_forbidden_key(item) for item in value)
    return False


def verify_envelope(envelope: dict[str, Any], *, key: str | None, prior_sequence: int | None = None, seen_nonces: set[str] | None = None, reference_time: datetime | None = None, max_clock_skew_seconds: int = 30, key_status: str = "active") -> dict[str, Any]:
    """Return an integrity verdict; authenticity is not real-world truth.

    Missing content integrity, unsupported schemas and material temporal
    uncertainty fail closed and never enter the trusted projection.
    """
    errors: list[str] = []
    warnings: list[str] = []
    nonce = envelope.get("nonce")
    sequence = envelope.get("source_sequence")
    if envelope.get("schema") != SUPPORTED_SCHEMA:
        errors.append("unsupported_schema")
    if not envelope.get("source_id"):
        errors.append("source_id_required")
    if not envelope.get("evidence_id"):
        errors.append("evidence_id_required")
    if not isinstance(nonce, str) or not nonce:
        errors.append("nonce_required")
    if not isinstance(sequence, int) or isinstance(sequence, bool) or sequence < 0:
        errors.append("source_sequence_required")
    elif prior_sequence is not None and sequence <= prior_sequence:
        errors.append("sequence_replay_or_regression")
    if seen_nonces is not None and isinstance(nonce, str) and nonce in seen_nonces:
        errors.append("nonce_reuse")

    if "payload" not in envelope:
        errors.append("payload_required")
    elif _contains_forbidden_key(envelope["payload"]):
        errors.append("forbidden_capability_or_secret_in_payload")
    supplied_digest = envelope.get("payload_digest")
    if not isinstance(supplied_digest, str) or not _SHA256.fullmatch(supplied_digest):
        errors.append("payload_digest_required_or_malformed")
    elif "payload" in envelope and supplied_digest != payload_digest(envelope["payload"]):
        errors.append("payload_digest_mismatch")

    if not isinstance(key, str) or not key:
        errors.append("verification_key_missing")
    elif key_status != "active":
        errors.append("verification_key_not_active")
    else:
        expected = sign_envelope(envelope, key)
        if not hmac.compare_digest(str(envelope.get("signature", "")), expected):
            errors.append("signature_invalid")
    if reference_time is not None:
        observed = _parse_time(envelope.get("observed_at"))
        if observed is None:
            errors.append("observed_at_invalid")
        else:
            skew = abs((reference_time.astimezone(timezone.utc) - observed).total_seconds())
            if skew > max_clock_skew_seconds:
                errors.append("clock_skew_exceeds_limit")
    if errors:
        disposition = "quarantined"
    elif warnings:
        disposition = "observed_with_limits"
    else:
        disposition = "accepted"
    identity_errors = {"signature_invalid", "verification_key_missing", "verification_key_not_active", "source_id_required", "evidence_id_required"}
    return {"schema": "apophis.integrity-verdict/v1", "disposition": disposition, "errors": sorted(set(errors)), "warnings": sorted(set(warnings)), "identity_authenticated": not any(x in errors for x in identity_errors), "content_integrity": "valid" if not any(x.startswith("payload_digest") for x in errors) else "invalid", "external_effect": "none"}
