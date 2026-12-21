from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from urllib.parse import urlparse

ALLOWED_TYPES = {"synthetic", "public_web", "official_open_data", "partner_export"}
ALLOWED_STATUS = {"synthetic", "unverified", "corroborated", "disputed", "stale", "quarantined"}


def _digest(item: dict) -> str:
    raw = "|".join(str(item.get(k, "")) for k in ("source_type", "source_url", "title", "excerpt"))
    return "sha256:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()


def export_evidence(item: dict, *, received_at: str | None = None) -> dict:
    if not isinstance(item, dict):
        raise ValueError("evidence must be an object")
    required = ("source_id", "evidence_id", "query_id", "source_type", "source_url", "title", "excerpt", "observed_at", "adapter_version", "classification", "scope", "status", "limitations")
    missing = [key for key in required if not item.get(key)]
    if missing:
        raise ValueError("missing evidence fields: " + ", ".join(missing))
    if item["source_type"] not in ALLOWED_TYPES or item["status"] not in ALLOWED_STATUS:
        raise ValueError("unsupported source type or status")
    if item["classification"] not in {"synthetic", "public", "internal", "sensitive", "restricted"}:
        raise ValueError("unsupported classification")
    if not isinstance(item["scope"], dict) or not item["scope"].get("purpose"):
        raise ValueError("scope purpose is required")
    if not isinstance(item["limitations"], list) or not item["limitations"]:
        raise ValueError("limitations are required")
    if len(item["excerpt"]) > 10000:
        raise ValueError("excerpt exceeds limit")
    parsed = urlparse(str(item["source_url"]))
    if item["source_type"] == "public_web" and parsed.scheme != "https":
        raise ValueError("public_web requires HTTPS")
    digest = item.get("source_hash") or item.get("payload_digest")
    if not digest:
        digest = _digest(item)
    if len(str(digest)) == 64:
        digest = "sha256:" + str(digest)
    if not str(digest).startswith("sha256:") or len(str(digest)) != 71:
        raise ValueError("invalid SHA-256 digest")
    received = received_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    return {
        "schema": "apophis.ace-recon-evidence/v1",
        "source_id": str(item["source_id"]),
        "evidence_id": str(item["evidence_id"]),
        "query_id": str(item["query_id"]),
        "source_type": str(item["source_type"]),
        "source_url": str(item["source_url"]),
        "title": str(item["title"]),
        "excerpt": str(item["excerpt"]),
        "payload_digest": str(digest),
        "observed_at": str(item["observed_at"]),
        "received_at": received,
        "adapter_version": str(item["adapter_version"]),
        "classification": str(item["classification"]),
        "scope": item["scope"],
        "status": str(item["status"]),
        "limitations": [str(x) for x in item["limitations"]],
        "external_effect": "none",
    }


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("input")
    parser.add_argument("output")
    args = parser.parse_args()
    item = json.loads(open(args.input, encoding="utf-8").read())
    envelope = export_evidence(item)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(envelope, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


if __name__ == "__main__":
    main()
