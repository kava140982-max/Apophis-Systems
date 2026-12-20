from __future__ import annotations

from typing import Any

MODES = ("normal", "degraded_data", "conflicted_evidence", "disconnected", "manual_preplanned")


def determine_mode(*, integrity_verdicts: list[dict[str, Any]], conflict_count: int, connector_available: bool = True) -> dict[str, Any]:
    if not connector_available:
        mode = "disconnected"
        reason = "Connector unavailable; digital input is not assumed current."
    elif any(v.get("disposition") == "quarantined" for v in integrity_verdicts):
        mode = "degraded_data"
        reason = "At least one input is quarantined by integrity controls."
    elif any(v.get("disposition") == "observed_with_limits" for v in integrity_verdicts):
        mode = "degraded_data"
        reason = "At least one input is accepted only with integrity limits."
    elif conflict_count > 0:
        mode = "conflicted_evidence"
        reason = "Evidence conflicts remain unresolved."
    elif not integrity_verdicts:
        mode = "manual_preplanned"
        reason = "No verified digital evidence is available."
    else:
        mode = "normal"
        reason = "No integrity or conflict trigger detected in the tested scope."
    return {"schema": "apophis.degradation-state/v1", "mode": mode, "reason": reason, "operational_effect": "none", "automatic_action": False, "human_review_required": mode != "normal"}
