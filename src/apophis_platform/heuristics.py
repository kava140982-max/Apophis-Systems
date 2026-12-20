from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from statistics import median
from typing import Any


def _time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def temporal_proximity(envelopes: list[dict[str, Any]], window_minutes: int = 15) -> list[dict[str, Any]]:
    links = []
    for index, left in enumerate(envelopes):
        for right in envelopes[index + 1:]:
            delta = abs((_time(left["observed_at"]) - _time(right["observed_at"])).total_seconds()) / 60
            if delta <= window_minutes and left.get("source", {}).get("source_id") != right.get("source", {}).get("source_id"):
                links.append({"left": left["evidence_id"], "right": right["evidence_id"], "relation": "temporally_near", "minutes": delta})
    return links


def source_diversity(envelopes: list[dict[str, Any]]) -> dict[str, Any]:
    sources = sorted({item.get("source", {}).get("source_id") for item in envelopes if item.get("source", {}).get("source_id")})
    families = sorted({item.get("family") for item in envelopes if item.get("family")})
    return {"independent_source_ids": sources, "source_count": len(sources), "family_count": len(families), "triangulation": "present" if len(sources) >= 2 else "limited"}


def robust_anomaly(values: list[float], threshold: float = 3.0) -> dict[str, Any]:
    if not values:
        return {"status": "not_assessable", "reason": "no_values"}
    center = median(values)
    deviations = [abs(value - center) for value in values]
    spread = median(deviations) or 1.0
    flags = [index for index, deviation in enumerate(deviations) if deviation / spread >= threshold]
    return {"status": "review" if flags else "no_anomaly_flagged", "baseline_median": center, "flagged_indices": flags, "method": "median_absolute_deviation_like_screen", "not_probability": True}


def cross_modal_alignment(envelopes: list[dict[str, Any]]) -> dict[str, Any]:
    families = {item.get("family") for item in envelopes if item.get("status") in {"unverified", "corroborated"}}
    required = {"environment_hydrology", "geo_space", "civil_signals_media"}
    # Map raw intake families to the higher-level Nordstern domains when declared.
    declared_domains = {item.get("metadata", {}).get("nordstern_domain") for item in envelopes}
    matched = required & declared_domains
    return {"status": "aligned_for_review" if len(matched) >= 2 else "insufficient", "matched_domains": sorted(matched), "raw_families": sorted(families), "required_for_high_confidence": sorted(required), "operational_effect": "none"}
