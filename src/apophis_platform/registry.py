from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class RegistryError(ValueError):
    pass


def load_registry(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    modules = data.get("modules")
    if data.get("schema") != "apophis-ai-module-toolbox/v1" or not isinstance(modules, list):
        raise RegistryError("unsupported or malformed toolbox catalog")
    if data.get("toolbox", {}).get("module_packages") != len(modules):
        raise RegistryError("declared module count does not match catalog")
    ids = [item.get("id") for item in modules]
    if len(ids) != len(set(ids)) or any(not isinstance(x, str) for x in ids):
        raise RegistryError("module IDs must be unique strings")
    for item in modules:
        if item.get("isolated") is not True:
            raise RegistryError(f"module {item.get('id')} is not marked isolated")
        if item.get("kind") not in {
            "local_helper_or_mock", "local_scenario_evaluator", "local_policy_decision",
            "local_privilege_policy_decision", "offline_mutational_security_test_harness",
            "iso_oriented_evidence_classification",
        }:
            raise RegistryError(f"unreviewed module kind: {item.get('kind')}")
    return data


def catalog_summary(data: dict[str, Any]) -> dict[str, Any]:
    modules = data["modules"]
    return {
        "count": len(modules),
        "languages": dict(sorted((language, sum(1 for m in modules if m.get("language") == language))
                                  for language in {m.get("language") for m in modules})),
        "execution_policy": "catalog-only; no automatic module invocation",
        "module_ids": [m["id"] for m in modules],
    }
