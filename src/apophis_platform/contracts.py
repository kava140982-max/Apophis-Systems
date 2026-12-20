from __future__ import annotations

from datetime import datetime
from typing import Any

ALLOWED_CLASSES = {"simulation", "measured", "calculated", "estimated", "simulated", "unavailable", "review"}
ALLOWED_STATUS = {"unverified", "corroborated", "disputed", "stale", "not_assessable"}


def validate_evidence(item: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    required = ("evidence_id", "source", "class", "status", "received_at", "limitations")
    for key in required:
        if key not in item:
            errors.append(f"missing:{key}")
    if item.get("class") not in ALLOWED_CLASSES:
        errors.append("invalid:class")
    if item.get("status") not in ALLOWED_STATUS:
        errors.append("invalid:status")
    if not isinstance(item.get("limitations"), list) or not item.get("limitations"):
        errors.append("limitations_required")
    source = item.get("source", {})
    if not isinstance(source, dict) or not source.get("source_id"):
        errors.append("source_id_required")
    try:
        datetime.fromisoformat(str(item.get("received_at", "")).replace("Z", "+00:00"))
    except ValueError:
        errors.append("invalid:received_at")
    return errors


def validate_claim(claim: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for key in ("claim_id", "claim", "scope", "plausibility", "why", "evidence_refs", "limitations", "next_check", "review"):
        if key not in claim:
            errors.append(f"missing:{key}")
    if claim.get("plausibility") not in {"Plausibel", "Plausibel mit Einschränkung", "Offen / nicht entscheidbar", "Unplausibel", "Widerlegt im geprüften Scope", "Nicht bewertbar"}:
        errors.append("invalid:plausibility")
    if not claim.get("evidence_refs"):
        errors.append("evidence_refs_required")
    review = claim.get("review", {})
    if review.get("operational_effect") != "none":
        errors.append("external_effect_forbidden")
    return errors
