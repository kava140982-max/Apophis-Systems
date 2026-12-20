from __future__ import annotations

from typing import Any

ROLES = {"analyst", "domain_reviewer", "data_owner", "security_owner", "approver"}
HIGH_RISK = {"personal", "sensitive", "critical_infrastructure", "law_enforcement", "military"}


def authorize_review(case: dict[str, Any], actors: dict[str, str]) -> dict[str, Any]:
    reasons = []
    if actors.get("analyst") == actors.get("approver"):
        reasons.append("segregation_of_duties_violation")
    if not actors.get("domain_reviewer"):
        reasons.append("domain_reviewer_missing")
    if case.get("decision_scope") in HIGH_RISK and not actors.get("security_owner"):
        reasons.append("security_owner_required")
    if case.get("operational_effect") != "none":
        reasons.append("external_effect_forbidden")
    return {"authorized": not reasons, "reasons": reasons, "required_roles": ["analyst", "domain_reviewer", "data_owner", "approver"], "operational_effect": "none"}
