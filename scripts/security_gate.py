from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = [
    ROOT / "deploy/docker/docker-compose.yml",
    ROOT / "deploy/k3s/core.yaml",
    ROOT / "deploy/k3s/storage.yaml",
    ROOT / "deploy/k3s/namespaces.yaml",
]


def main() -> int:
    problems: list[str] = []
    for path in TARGETS:
        text = path.read_text(encoding="utf-8")
        if "latest" in text:
            problems.append(f"{path}: mutable image tag 'latest'")
        if "change-me" in text:
            problems.append(f"{path}: placeholder credential in deployment manifest")
    compose = (ROOT / "deploy/docker/docker-compose.yml").read_text(encoding="utf-8")
    for required in ("POSTGRES_PASSWORD: ${", "MINIO_ROOT_PASSWORD: ${", "no-new-privileges:true"):
        if required not in compose:
            problems.append(f"docker-compose.yml: missing {required}")
    core = (ROOT / "deploy/k3s/core.yaml").read_text(encoding="utf-8")
    storage = (ROOT / "deploy/k3s/storage.yaml").read_text(encoding="utf-8")
    for name, text in (("core", core), ("storage", storage)):
        for required in ("runAsNonRoot: true", "allowPrivilegeEscalation: false", "seccompProfile: {type: RuntimeDefault}"):
            if required not in text:
                problems.append(f"{name}: missing {required}")
    if problems:
        print("SECURITY GATE FAILED")
        print("\n".join(f"- {item}" for item in problems))
        return 1
    print("SECURITY GATE PASSED: deployment defaults contain no mutable latest tag or placeholder credential")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
