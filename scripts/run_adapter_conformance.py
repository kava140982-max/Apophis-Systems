from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from apophis_platform.adapters import ingest_from_adapter, synthetic_catalog


def run(write=True):
    source = synthetic_catalog()
    result = ingest_from_adapter(source, authorized=True)
    report = {"schema": "apophis-adapter-conformance/v1", "mode": "synthetic-first", "adapter": source["adapter_id"], "families_received": sorted({e.get("family") for e in result["envelopes"]}), "received": result["received"], "accepted": result["accepted"], "rejected": result["rejected"], "payload_execution": False, "external_effect": "none", "plausibility": "not_run", "report": result}
    if write:
        out = ROOT / "build/v0.2/adapter-conformance.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    print(json.dumps(run(write=not args.check_only), ensure_ascii=False))
