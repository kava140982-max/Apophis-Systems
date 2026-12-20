from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main() -> int:
    files = sorted(ROOT.glob("config/**/*.json")) + sorted(ROOT.glob("schemas/*.json")) + sorted(ROOT.glob("fixtures/**/*.json"))
    for path in files:
        json.loads(path.read_text(encoding="utf-8"))
    required = [
        ROOT / "schemas/apophis-platform-evidence-v1.schema.json",
        ROOT / "schemas/apophis-provenance-v1.schema.json",
        ROOT / "schemas/apophis-incident-v1.schema.json",
    ]
    missing = [str(path.relative_to(ROOT)) for path in required if not path.exists()]
    if missing:
        raise SystemExit("missing schemas: " + ", ".join(missing))
    print(f"validated JSON syntax and required schema files: {len(files)} files")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
