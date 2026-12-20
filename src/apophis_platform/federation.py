from __future__ import annotations

from typing import Any


def simulate_federated_exchange(records: list[dict[str, Any]]) -> dict[str, Any]:
    accepted, rejected = [], []
    for record in records:
        required = {"record_id", "owner", "purpose", "classification", "consent", "payload_digest"}
        missing = sorted(required - set(record))
        if missing or record.get("consent") is not True or record.get("purpose") != "synthetic-resilience":
            rejected.append({"record_id": record.get("record_id", "unknown"), "reason": "policy_denied", "missing": missing})
        else:
            accepted.append({"record_id": record["record_id"], "owner": record["owner"], "classification": record["classification"], "payload_digest": record["payload_digest"]})
    return {"schema": "apophis-federated-simulation/v1", "accepted": accepted, "rejected": rejected,
            "data_exchange": "synthetic-only", "external_effect": "none", "exit_test": {"exportable": True, "central_copy_required": False}}
