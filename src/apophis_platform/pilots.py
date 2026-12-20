from __future__ import annotations

from statistics import median
from typing import Any

from .plausibility import assess_claim


def run_price_pilot(snapshot: list[dict[str, Any]]) -> dict[str, Any]:
    """Assess a public/synthetic price snapshot; never recommends automatic repricing."""
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in snapshot:
        grouped.setdefault(row["product_id"], []).append(row)
    results = []
    for product_id, rows in grouped.items():
        prices = [float(row["price_eur"]) for row in rows]
        med = median(prices)
        evidence = [{
            "evidence_id": row["evidence_id"], "source": {"source_id": row["source_id"]},
            "class": row.get("class", "measured"), "status": row.get("status", "corroborated"),
            "observed_at": row.get("observed_at"), "limitations": row.get("limitations", []),
            "derivation_refs": row.get("derivation_refs", []),
        } for row in rows]
        assessment = assess_claim(
            f"Der beobachtete Marktpreis für {product_id} liegt nahe {med:.2f} EUR.",
            evidence, scope={"region": "EU/DE", "as_of": "2026-12-20", "domain": "retail-price"},
            claim_id=f"price-{product_id}",
        )
        results.append({"product_id": product_id, "observations": len(rows), "median_price_eur": med, "assessment": assessment})
    return {"schema": "apophis-price-pilot/v1", "profile": "evidence-lab", "operational_effect": "none", "results": results,
            "limitations": ["Synthetische öffentliche Preis-Snapshots; keine automatische Preisänderung.", "Median ist eine Lagebeschreibung, kein fairer Preis und keine Gewinnempfehlung."]}
