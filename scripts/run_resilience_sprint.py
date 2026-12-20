from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from apophis_platform.adversarial_lab import run_directory


if __name__ == "__main__":
    report = run_directory(ROOT / "fixtures" / "adversarial")
    out = ROOT / "build" / "resilience-sprint"
    out.mkdir(parents=True, exist_ok=True)
    (out / "adversarial-lab-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"passed": report["passed"], "scenario_count": len(report["results"]), "external_effect": report["external_effect"]}, ensure_ascii=False))
    raise SystemExit(0 if report["passed"] else 1)
