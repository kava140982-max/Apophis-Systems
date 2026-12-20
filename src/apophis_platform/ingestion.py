from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

FAMILIES = {"acoustic_vibration", "electromagnetic_optical", "machine_logic", "physical_chemical_biological", "temporal_event"}
CLASSES = {"simulation", "measured", "calculated", "estimated", "simulated", "unavailable", "review"}


def _iso(value: str) -> bool:
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
        return True
    except (AttributeError, ValueError):
        return False


def payload_digest(payload: Any) -> str:
    raw = payload if isinstance(payload, bytes) else json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def receive(record: dict[str, Any], *, received_at: str = "2026-12-20T12:00:00Z", authorized: bool = True) -> dict[str, Any]:
    """Receive any modality as a metadata-rich envelope; never execute payloads."""
    errors: list[str] = []
    for key in ("record_id", "source_id", "family", "modality", "observed_at", "payload"):
        if key not in record:
            errors.append(f"missing:{key}")
    if record.get("family") not in FAMILIES:
        errors.append("invalid:family")
    if not _iso(record.get("observed_at")) or not _iso(received_at):
        errors.append("invalid:timestamp")
    classification = record.get("classification", "unknown")
    if classification == "unknown":
        errors.append("classification_required")
    if not authorized:
        errors.append("authorization_denied")
    metadata = record.get("metadata") or {}
    if record.get("family") in {"acoustic_vibration", "physical_chemical_biological"} and not metadata.get("unit"):
        errors.append("unit_required")
    if record.get("family") == "machine_logic" and not (metadata.get("schema_or_protocol") or metadata.get("protocol")):
        errors.append("protocol_required")
    limitations = record.get("limitations") or ["Raw payload received; semantic interpretation pending."]
    envelope = {
        "schema": "apophis.ingestion-envelope/v1", "evidence_id": f"ingest-{record.get('record_id', 'unknown')}",
        "source": {"source_id": record.get("source_id", "unknown"), "source_version": record.get("source_version", "unknown")},
        "family": record.get("family"), "modality": record.get("modality"), "class": record.get("class", "unavailable"),
        "status": "not_assessable" if errors else "unverified", "observed_at": record.get("observed_at"),
        "received_at": received_at, "payload_digest": payload_digest(record.get("payload")), "metadata": metadata,
        "data_classification": classification, "limitations": limitations, "validation_errors": errors,
        "external_effect": "none", "payload_execution": False,
    }
    if envelope["class"] not in CLASSES:
        envelope["validation_errors"].append("invalid:class")
        envelope["status"] = "not_assessable"
    return envelope


def receive_batch(records: list[dict[str, Any]], *, authorized: bool = True) -> dict[str, Any]:
    envelopes = [receive(item, authorized=authorized) for item in records]
    digests = [item["payload_digest"] for item in envelopes]
    duplicates = sorted({digest for digest in digests if digests.count(digest) > 1})
    for item in envelopes:
        if item["payload_digest"] in duplicates:
            item["validation_errors"].append("duplicate_payload_digest")
            item["status"] = "not_assessable"
    return {"schema": "apophis.ingestion-batch/v1", "received": len(envelopes), "accepted": sum(not item["validation_errors"] for item in envelopes), "rejected": sum(bool(item["validation_errors"]) for item in envelopes), "duplicate_digests": duplicates, "envelopes": envelopes, "external_effect": "none"}
