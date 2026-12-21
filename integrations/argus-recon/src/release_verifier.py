from __future__ import annotations

from typing import Any


ALLOWED_STAGES = {"synthetic", "authorized_public", "restricted_review_only"}


def verify_release(*, policy: dict[str, Any], test_summary: dict[str, Any],
                    audit_chain_verified: bool, stage: str) -> dict[str, Any]:
    failures: list[str] = []
    if stage not in ALLOWED_STAGES:
        failures.append("unknown pilot stage")
    if policy.get("external_effect") != "none" or policy.get("operational_actions") is not False:
        failures.append("operational effect is not disabled")
    if stage != "synthetic" and policy.get("live_connectors") is not True:
        failures.append("non-synthetic stage requires an explicitly reviewed connector")
    if not audit_chain_verified:
        failures.append("audit chain is not verified")
    if test_summary.get("failed", 0) != 0 or test_summary.get("not_run", 0) != 0:
        failures.append("tests failed or were not run")
    if test_summary.get("unknown_statuses", 0) != 0:
        failures.append("unknown test status present")
    return {"stage": stage, "decision": "RELEASE" if not failures else "BLOCKED",
            "failures": failures, "operational_effect": "none"}
