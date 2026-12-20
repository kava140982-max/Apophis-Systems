from __future__ import annotations

import argparse
import json
from pathlib import Path

from .demo import run_demo
from .profiles import get_profile, load_profiles
from .registry import catalog_summary, load_registry
from scripts.build_v02 import build as build_v02

PROJECT_ROOT = Path(__file__).resolve().parents[2]
WORKSPACE_ROOT = PROJECT_ROOT.parent
PROFILE_PATH = PROJECT_ROOT / "config" / "profiles.json"
CATALOG_PATH = PROJECT_ROOT / "registry" / "toolbox-modules.json"


def _json(value):
    print(json.dumps(value, indent=2, ensure_ascii=False))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="apophis-platform", description="Lokaler Apophis European Platform MVP")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="Plattformkonfiguration und Abhängigkeiten prüfen")
    sub.add_parser("profiles", help="konfigurierbare Produktprofile anzeigen")
    show = sub.add_parser("show-profile", help="ein Profil und seine Aktivierungsgrenzen anzeigen")
    show.add_argument("profile_id")
    demo = sub.add_parser("demo", help="synthetischen CSP+Green_Eye+ACSC+Workbench-Demolauf ausführen")
    demo.add_argument("--output", type=Path, default=PROJECT_ROOT / "build" / "demo")
    build = sub.add_parser("build-v02", help="zehn Arbeitspakete als lokalen synthetischen Build ausführen")
    build.add_argument("--check-only", action="store_true")
    args = parser.parse_args(argv)

    try:
        profiles = load_profiles(PROFILE_PATH)
        registry = load_registry(CATALOG_PATH)
        summary = catalog_summary(registry)
        if args.command == "status":
            _json({"platform": profiles["platform_name"], "build": "0.1.0", "profiles": len(profiles["profiles"]),
                   "toolbox_module_count": summary["count"], "catalog_execution": summary["execution_policy"],
                   "external_actions": "disabled", "profile_ids": [p["id"] for p in profiles["profiles"]]})
            return 0
        if args.command == "profiles":
            _json([{k: p[k] for k in ("id", "name", "purpose", "maturity")} for p in profiles["profiles"]])
            return 0
        if args.command == "show-profile":
            profile = get_profile(profiles, args.profile_id)
            module_ids = set(summary["module_ids"])
            missing = [cap for cap in profile["capabilities"] if cap not in module_ids]
            if missing:
                raise ValueError(f"profile references unknown toolbox modules: {missing}")
            _json(profile)
            return 0
        if args.command == "demo":
            report = run_demo(PROJECT_ROOT, args.output.resolve())
            _json(report)
            return 0
        if args.command == "build-v02":
            _json(build_v02(args.check_only))
            return 0
    except (OSError, ValueError, json.JSONDecodeError, RuntimeError) as exc:
        parser.exit(2, f"error: {exc}\n")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
