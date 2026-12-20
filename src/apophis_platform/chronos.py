from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def _parse(value: Any) -> datetime:
    if not isinstance(value, str) or not value:
        raise ValueError("observed_at_required")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("observed_at_timezone_required")
    return parsed.astimezone(timezone.utc)


def evaluate_staleness(envelope: dict[str, Any], ttl_seconds: int, reference_time: datetime) -> dict[str, Any]:
    """Return a copy with deterministic freshness evaluation; never invent defaults."""
    result = dict(envelope)
    limitations = list(result.get("limitations") or [])
    errors = list(result.get("validation_errors") or [])
    if ttl_seconds < 0:
        raise ValueError("ttl_seconds_must_be_non_negative")
    if reference_time.tzinfo is None:
        raise ValueError("reference_time_timezone_required")
    try:
        observed = _parse(result.get("observed_at"))
    except ValueError as exc:
        result["status"] = "not_assessable"
        errors.append(str(exc))
        result["validation_errors"] = sorted(set(errors))
        result["limitations"] = limitations
        result["chronos"] = {"status": "invalid", "ttl_seconds": ttl_seconds}
        return result
    reference = reference_time.astimezone(timezone.utc)
    age_seconds = (reference - observed).total_seconds()
    if age_seconds < 0:
        result["status"] = "not_assessable"
        limitations.append("observed_at liegt nach reference_time; Zeitordnung nicht prüfbar.")
        result["chronos"] = {"status": "invalid", "age_seconds": age_seconds, "ttl_seconds": ttl_seconds}
    elif age_seconds > ttl_seconds:
        result["status"] = "stale"
        limitations.append(f"TTL überschritten: {age_seconds:.3f}s > {ttl_seconds}s.")
        result["chronos"] = {"status": "stale", "age_seconds": age_seconds, "ttl_seconds": ttl_seconds}
    else:
        result["chronos"] = {"status": "fresh", "age_seconds": age_seconds, "ttl_seconds": ttl_seconds}
    result["limitations"] = sorted(set(limitations))
    result["validation_errors"] = sorted(set(errors))
    return result
