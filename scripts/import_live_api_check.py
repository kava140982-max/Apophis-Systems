from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from apophis_platform.live_sources import normalize_check


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=ROOT / "data/live-apis/API-CHECK-2026-12-20.json")
    parser.add_argument("--output", type=Path, default=ROOT / "config/live-source-registry-v1.json")
    args = parser.parse_args()
    registry = normalize_check(json.loads(args.input.read_text(encoding="utf-8")))
    args.output.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"sources": len(registry["sources"]), "summary": registry["summary"], "live_activation": registry["live_activation"], "plausibility": registry["plausibility"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
