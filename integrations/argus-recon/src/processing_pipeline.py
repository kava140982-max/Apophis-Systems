from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from statistics import median
from typing import Any


def _parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _digest(record: dict[str, Any]) -> str:
    payload = json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _mad(values: list[float]) -> float:
    center = median(values)
    return median([abs(value - center) for value in values])


def process_records(records: list[dict[str, Any]], *, as_of: str, stale_after_seconds: int = 3600,
                    anomaly_threshold: float = 3.5, minimum_baseline_size: int = 3,
                    baseline_window_seconds: int | None = None) -> dict[str, Any]:
    """Normalize records and produce review-only anomaly signals.

    This function never changes an operational status and never emits commands.
    An anomaly is a statistical review signal, not a cause or a decision.
    """
    if not isinstance(records, list) or not records:
        raise ValueError("records must be a non-empty list")
    if stale_after_seconds < 0 or anomaly_threshold <= 0 or minimum_baseline_size < 3:
        raise ValueError("invalid staleness, threshold or minimum baseline configuration")
    if baseline_window_seconds is not None and baseline_window_seconds < 0:
        raise ValueError("baseline_window_seconds must be non-negative")
    reference = _parse_time(as_of)
    seen: set[str] = set()
    normalized: list[dict[str, Any]] = []
    anomalies: list[dict[str, Any]] = []
    # A baseline is only meaningful for the same metric, unit and scope.
    values_by_baseline: dict[tuple[str, str, str], list[tuple[int, float]]] = {}

    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise ValueError("record must be an object")
        required = ("record_id", "source_id", "observed_at", "metric", "value", "unit", "scope")
        missing = [key for key in required if key not in record]
        if missing:
            raise ValueError("missing record fields: " + ", ".join(missing))
        if not isinstance(record["value"], (int, float)) or isinstance(record["value"], bool):
            raise ValueError("value must be numeric")
        if not math.isfinite(float(record["value"])):
            raise ValueError("value must be finite")
        if not record["scope"] or not record["unit"]:
            raise ValueError("scope and unit are required")
        digest = _digest(record)
        duplicate = digest in seen
        seen.add(digest)
        age = (reference - _parse_time(record["observed_at"])).total_seconds()
        status = "duplicate" if duplicate else "accepted"
        if age < 0:
            status = "not_assessable"
        elif age > stale_after_seconds:
            status = "stale"
        normalized_record = {**record, "payload_digest": digest, "age_seconds": age, "status": status}
        normalized.append(normalized_record)
        if status == "accepted" and (baseline_window_seconds is None or age <= baseline_window_seconds):
            baseline_key = (str(record["metric"]), str(record["unit"]), str(record["scope"]))
            values_by_baseline.setdefault(baseline_key, []).append((index, float(record["value"])))

    for (metric, unit, scope), indexed_values in values_by_baseline.items():
        values = [value for _, value in indexed_values]
        if len(values) < minimum_baseline_size:
            continue
        center = median(values)
        mad = _mad(values)
        scale = mad if mad > 0 else max(abs(center) * 0.01, 1e-9)
        for index, value in indexed_values:
            score = 0.6745 * abs(value - center) / scale
            if score >= anomaly_threshold:
                anomalies.append({
                    "record_id": normalized[index]["record_id"],
                    "metric": metric,
                    "unit": unit,
                    "scope": scope,
                    "baseline_count": len(values),
                    "baseline_window_seconds": baseline_window_seconds,
                    "signal": "robust_mad_outlier",
                    "score": round(score, 4),
                    "baseline_median": center,
                    "baseline_mad": mad,
                    "review_state": "pending_human_review",
                    "operational_effect": "none",
                    "explanation": "Wert liegt außerhalb der robusten Vergleichsbasis; Ursache nicht bestimmt.",
                })

    return {
        "schema": "argus-recon.processing-result/v1",
        "as_of": as_of,
        "records": normalized,
        "anomalies": anomalies,
        "review_required": bool(anomalies) or any(row["status"] != "accepted" for row in normalized),
        "operational_effect": "none",
    }
