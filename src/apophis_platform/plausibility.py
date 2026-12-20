from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from typing import Any

LEVELS = (
    "Plausibel", "Plausibel mit Einschränkung", "Offen / nicht entscheidbar",
    "Unplausibel", "Widerlegt im geprüften Scope", "Nicht bewertbar",
)


def _parse(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def assess_claim(claim: str, evidence: list[dict[str, Any]], *, scope: dict[str, str],
                 claim_id: str = "claim-unknown", freshness_days: int = 30) -> dict[str, Any]:
    """Return an explainable, non-probabilistic plausibility assessment."""
    if not evidence:
        level = "Nicht bewertbar"
        why = "Keine Evidenz mit dem Claim verknüpft."
    else:
        statuses = Counter(item.get("status", "not_assessable") for item in evidence)
        classes = Counter(item.get("class", "unavailable") for item in evidence)
        limitations: list[str] = []
        now = datetime.now(timezone.utc)
        stale = False
        for item in evidence:
            observed = _parse(item.get("observed_at"))
            if observed and (now - observed).days > freshness_days:
                stale = True
        sources = [item.get("source", {}).get("source_id") for item in evidence]
        unique_sources = {source for source in sources if source}
        dependencies = []
        for source in unique_sources:
            refs = [item.get("derivation_refs", []) for item in evidence if item.get("source", {}).get("source_id") == source]
            if sum(bool(ref) for ref in refs) > 1:
                dependencies.append(source)
        contradicted = statuses.get("disputed", 0) >= max(1, len(evidence) // 2)
        corroborated = statuses.get("corroborated", 0) >= 2
        if all(item.get("status") == "not_assessable" for item in evidence):
            level = "Nicht bewertbar"
            why = "Alle verknüpften Evidenzen sind nicht bewertbar."
        elif contradicted:
            level = "Widerlegt im geprüften Scope"
            why = "Die Mehrheit der geprüften Evidenzen ist widersprüchlich oder widerlegt den Claim."
        elif corroborated and len(unique_sources) >= 2 and not stale:
            level = "Plausibel"
            why = "Mindestens zwei Quellen liefern zeitnahe, korroborierte Evidenz im angegebenen Scope."
        elif any(item.get("status") == "corroborated" for item in evidence):
            level = "Plausibel mit Einschränkung"
            why = "Der Claim wird teilweise gestützt, aber Quellenabdeckung oder Unabhängigkeit ist begrenzt."
        else:
            level = "Offen / nicht entscheidbar"
            why = "Die Evidenz ist zu dünn, unbestätigt oder nicht vergleichbar."
        if stale:
            limitations.append(f"Mindestens eine Evidenz ist älter als {freshness_days} Tage.")
        if len(unique_sources) < 2:
            limitations.append("Keine unabhängige Quellen-Triangulation nachgewiesen.")
        if dependencies:
            limitations.append(f"Quellenabhängigkeit erkannt: {sorted(dependencies)}.")
        if any(item.get("class") in {"simulation", "simulated", "estimated"} for item in evidence):
            limitations.append("Mindestens eine Evidenz ist Simulation oder Schätzung.")
        if not limitations:
            limitations.append("Keine zusätzliche Einschränkung im lokalen Prüfscope erkannt.")
    return {
        "claim_id": claim_id,
        "claim": claim,
        "scope": scope,
        "as_of": scope.get("as_of"),
        "plausibility": level,
        "why": why,
        "evidence_refs": [item.get("evidence_id", "unknown") for item in evidence],
        "contra_evidence": [item.get("evidence_id") for item in evidence if item.get("status") == "disputed"],
        "source_status": "corroborated" if any(item.get("status") == "corroborated" for item in evidence) else "not_assessable",
        "limitations": locals().get("limitations", ["Keine Evidenz vorhanden."]),
        "next_check": "Neue unabhängige Evidenz im festgelegten Scope prüfen.",
        "review": {"state": "pending_human_review", "reviewer_role": "domain-reviewer", "operational_effect": "none"},
    }
