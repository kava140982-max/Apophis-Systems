from __future__ import annotations

from typing import Any


def evaluate_review_artifact(artifact: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    if artifact.get("operational_effect") != "none":
        errors.append("external_effect_forbidden")
    if artifact.get("schema") != "apophis.muse-synthesis/v1":
        errors.append("invalid_synthesis_schema")
    if not artifact.get("evidence_refs"):
        errors.append("evidence_refs_required")
    return {"decision": "ALLOWED" if not errors else "DENIED", "errors": errors, "operational_effect": "none"}
