from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ProductFamilyError(ValueError):
    pass


_REQUIRED_LINES = {"nyx", "aegis", "atlas", "hermes"}


def load_product_family(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != "apophis-systems/product-family-v1":
        raise ProductFamilyError("unsupported product-family schema")
    family = data.get("family")
    core = data.get("core")
    lines = data.get("product_lines")
    if not isinstance(family, dict) or family.get("id") != "apophis-systems":
        raise ProductFamilyError("family must be apophis-systems")
    if family.get("dashboard_status") != "not_built":
        raise ProductFamilyError("dashboard must remain not_built")
    if not isinstance(core, dict) or core.get("id") != "aether":
        raise ProductFamilyError("Aether Core is required")
    if core.get("external_actions") != "disabled":
        raise ProductFamilyError("Aether Core must prohibit external actions")
    if not isinstance(lines, list) or {line.get("id") for line in lines} != _REQUIRED_LINES:
        raise ProductFamilyError("product lines must be exactly Nyx, Aegis, Atlas and Hermes")
    for line in lines:
        for key in ("id", "name", "domain", "purpose", "allowed_modes", "forbidden_uses", "external_actions"):
            if key not in line:
                raise ProductFamilyError(f"{line.get('id')}: missing {key}")
        if line["external_actions"] != "disabled":
            raise ProductFamilyError(f"{line['id']}: external actions must be disabled")
    shared = data.get("shared_rules", {})
    if shared.get("synthetic_first") is not True or shared.get("plausibility_not_probability") is not True:
        raise ProductFamilyError("synthetic-first and non-probabilistic plausibility are mandatory")
    return data


def get_product_line(data: dict[str, Any], line_id: str) -> dict[str, Any]:
    for line in data["product_lines"]:
        if line["id"] == line_id:
            return line
    raise ProductFamilyError(f"unknown product line: {line_id}")


def family_summary(data: dict[str, Any]) -> dict[str, Any]:
    return {
        "family": data["family"]["name"],
        "core": data["core"]["name"],
        "product_lines": [line["name"] for line in data["product_lines"]],
        "dashboard_status": data["family"]["dashboard_status"],
        "external_actions": data["core"]["external_actions"],
        "synthetic_first": data["shared_rules"]["synthetic_first"],
    }
