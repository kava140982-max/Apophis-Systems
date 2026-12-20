from __future__ import annotations

from datetime import datetime
from typing import Any

from ..chronos import evaluate_staleness
from ..muse import DeterministicSyntheticMuse, MuseSynthesizer
from ..policy_gate import evaluate_review_artifact


def evaluate(envelopes: list[dict[str, Any]], *, reference_time: datetime, ttl_seconds: int = 3600, use_muse: bool = True) -> dict[str, Any]:
    checked = [evaluate_staleness(item, ttl_seconds, reference_time) for item in envelopes]
    errors: list[str] = []
    contra: list[str] = []
    valid: list[dict[str, Any]] = []
    for item in checked:
        item_errors: list[str] = []
        evidence_id = item.get("evidence_id", "unknown")
        metadata = item.get("metadata") or {}
        if item.get("status") in {"stale", "not_assessable"}:
            item_errors.append("not_assessable")
        if metadata.get("location_scope") != "hydrology-fixture":
            item_errors.append("location_scope")
        if item.get("modality") == "water-level" and metadata.get("unit") != "m":
            item_errors.append("unit_m_required")
        if item.get("modality") == "precipitation" and metadata.get("unit") != "mm":
            item_errors.append("unit_mm_required")
        if item_errors:
            errors.extend(f"{evidence_id}:{error}" for error in item_errors)
        else:
            valid.append(item)
    source_ids = {item.get("source", {}).get("source_id") for item in valid}
    if len(valid) < 2 or len(source_ids) < 2:
        errors.append("two_independent_envelopes_required")
    modalities = {item.get("modality") for item in valid}
    if not errors and {"water-level", "precipitation"}.issubset(modalities):
        level = "Plausibel"
        why = "Synthetische Pegel- und Niederschlagsbeobachtung teilen Scope und Zeitfenster; die Werte zeigen ein konsistentes Muster im Prüfbereich."
    else:
        level = "Offen / nicht entscheidbar"
        why = "Die synthetische Evidenz ist unvollständig, widersprüchlich oder nicht vergleichbar."
    rain_zero = any(x.get("modality") == "precipitation" and x.get("payload", {}).get("value") == 0 for x in valid)
    for item in valid:
        if item.get("modality") == "water-level" and item.get("payload", {}).get("value", 0) > 2 and rain_zero:
            contra.append(item.get("evidence_id", "unknown"))
    if contra:
        level = "Offen / nicht entscheidbar"
        why = "Pegelanstieg und fehlender Niederschlag stehen im geprüften synthetischen Scope in Spannung; weitere Oberlauf-Evidenz ist erforderlich."
    code_result = {"plausibility": level, "why": why, "contra_evidence": contra, "evidence_refs": [x.get("evidence_id", "unknown") for x in checked], "next_check": "Unabhängige Oberlauf- und Zeitreihen-Evidenz prüfen.", "errors": sorted(set(errors)), "chronos": checked}
    if errors:
        return {"schema": "apophis.review-case/v1", "status": "not_assessable", "code_evaluation": code_result, "muse": None, "policy": {"decision": "DENIED", "errors": sorted(set(errors)), "operational_effect": "none"}, "operational_effect": "none"}
    muse = None
    policy = {"decision": "ALLOWED", "errors": [], "operational_effect": "none"}
    if use_muse:
        input_artifact = {"claim": "Pegelanstieg steht im Zusammenhang mit Niederschlag.", "why": why, "input_plausibility": level, "evidence_refs": code_result["evidence_refs"], "contra_evidence": contra, "next_check": code_result["next_check"]}
        muse = MuseSynthesizer(DeterministicSyntheticMuse()).synthesize(input_artifact)
        policy = evaluate_review_artifact(muse)
    return {"schema": "apophis.review-case/v1", "status": "allowed" if policy["decision"] == "ALLOWED" else "not_assessable", "code_evaluation": code_result, "muse": muse, "policy": policy, "operational_effect": "none"}
