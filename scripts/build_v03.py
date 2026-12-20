from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from apophis_platform.modules.atlas_hydrology import evaluate


def run() -> dict:
    output = ROOT / "build" / "v0.3"
    output.mkdir(parents=True, exist_ok=True)
    results = {}
    for name in ("hydrology_positive.json", "hydrology_contra.json", "hydrology_fail_closed.json"):
        fixture = json.loads((ROOT / "fixtures" / "atlas" / name).read_text(encoding="utf-8"))
        reference = datetime.fromisoformat(fixture["reference_time"].replace("Z", "+00:00"))
        result = evaluate(fixture["envelopes"], reference_time=reference, ttl_seconds=3600)
        results[name] = result
        (output / name.replace(".json", ".result.json")).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report = {"schema": "apophis.build-report/v0.3", "synthetic": True, "external_effect": "none", "payload_execution": False, "module": "atlas.hydrology-review", "results": {k: {"status": v["status"], "plausibility": v["code_evaluation"]["plausibility"], "muse_called": v["muse"] is not None} for k, v in results.items()}, "known_limits": ["Keine realen Daten; keine externe Modellanbindung; keine Produktionsfreigabe."]}
    (output / "build-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
