from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build" / "release-manifest.json"
EXCLUDED = {".git", ".venv", "__pycache__", "build"}

def main() -> int:
    files = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or any(part in EXCLUDED for part in path.parts):
            continue
        files.append({"path": str(path.relative_to(ROOT)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        commit = "unavailable"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"schema":"apophis.release-provenance/v1", "commit":commit, "files":files, "external_effect":"none"}, indent=2) + "\n", encoding="utf-8")
    print(f"created {OUT} with {len(files)} files")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
