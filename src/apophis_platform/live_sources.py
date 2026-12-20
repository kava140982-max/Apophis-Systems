from __future__ import annotations

from typing import Any

STATUS_MAP = {"measured": "measured", "unavailable": "unavailable", "configured": "configured", "not_configured": "not_configured"}


def normalize_check(check: dict[str, Any]) -> dict[str, Any]:
    sources = []
    for result in check.get("results", []):
        status = result.get("status", "unavailable")
        sources.append({
            "source_id": result.get("id"),
            "name": result.get("name"),
            "category": result.get("cat"),
            "entity": result.get("entity"),
            "sync": result.get("sync"),
            "auth": result.get("auth", "none"),
            "url": result.get("url"),
            "observed_status": STATUS_MAP.get(status, "unavailable"),
            "live_enabled": False,
            "last_checked_at": check.get("checkedAt"),
            "sample_count": result.get("count"),
            "latency_ms": result.get("ms"),
            "via": result.get("via"),
            "limitations": [result.get("error")] if result.get("error") else ["Imported from external API check; freshness must be revalidated before use.", "No plausibility level assigned at registry import."],
        })
    return {"schema": "apophis-live-source-registry/v1", "source_check_at": check.get("checkedAt"), "source_check_total": check.get("total"), "live_activation": "disabled", "external_effect": "none", "plausibility": "not_run", "sources": sources, "summary": {"measured": sum(s["observed_status"] == "measured" for s in sources), "unavailable": sum(s["observed_status"] == "unavailable" for s in sources), "configured": sum(s["observed_status"] == "configured" for s in sources), "not_configured": sum(s["observed_status"] == "not_configured" for s in sources)}}


def registry_health(registry: dict[str, Any]) -> dict[str, Any]:
    sources = registry.get("sources", [])
    return {"source_count": len(sources), "live_enabled_count": sum(bool(s.get("live_enabled")) for s in sources), "measured_at_import": sum(s.get("observed_status") == "measured" for s in sources), "unavailable": [s.get("source_id") for s in sources if s.get("observed_status") == "unavailable"], "not_configured": [s.get("source_id") for s in sources if s.get("observed_status") == "not_configured"], "external_effect": registry.get("external_effect"), "plausibility": registry.get("plausibility")}
