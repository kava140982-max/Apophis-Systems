from __future__ import annotations

from typing import Any

REQUIRED_MODULES = {"geo_space", "environment_hydrology", "mobility_logistics", "critical_infrastructure", "population_buildings", "civil_signals_media", "governance_legal_budget", "assurance_review"}


def validate_nordstern(config: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if config.get("schema") != "apophis-nordstern/v1":
        errors.append("unsupported_schema")
    if config.get("status") != "design-only":
        errors.append("live_activation_forbidden")
    boundary = config.get("action_boundary", {})
    if boundary.get("default_external_effect") != "none" or boundary.get("automatic_actions") is not False:
        errors.append("action_boundary_not_fail_closed")
    modules = {item.get("id") for item in config.get("modules", [])}
    errors.extend(f"missing_module:{module}" for module in sorted(REQUIRED_MODULES - modules))
    return errors


def nordstern_summary(config: dict[str, Any]) -> dict[str, Any]:
    errors = validate_nordstern(config)
    return {"schema": config.get("schema"), "title": config.get("title"), "status": config.get("status"), "module_count": len(config.get("modules", [])), "module_ids": sorted(item["id"] for item in config.get("modules", [])), "validation": "valid" if not errors else "invalid", "errors": errors, "external_effect": "none"}
