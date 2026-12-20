from __future__ import annotations

import hashlib
import tarfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build" / "backups"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    archive = OUT / f"apophis-systems-{stamp}.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        for path in sorted(ROOT.rglob("*")):
            if any(part in {".git", ".venv", "__pycache__", "backups"} for part in path.parts):
                continue
            if path.is_file():
                tar.add(path, arcname=path.relative_to(ROOT))
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    manifest = archive.with_suffix(archive.suffix + ".sha256")
    manifest.write_text(f"{digest}  {archive.name}\n", encoding="utf-8")
    print(f"created {archive}\nsha256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
