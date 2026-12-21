from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from processing_pipeline import process_records

SCHEMA = "apophis.ace-recon-evidence/v1"
SOURCE_TYPES = {"synthetic", "public_web", "official_open_data", "partner_export"}
CLASSIFICATIONS = {"synthetic", "public", "internal", "sensitive", "restricted"}
UNIT_CONVERSIONS = {
    ("mm/s", "um/s"): 1000.0,
    ("um/s", "mm/s"): 0.001,
    ("m/s", "mm/s"): 1000.0,
    ("mm/s", "m/s"): 0.001,
}
REQUIRED_PROVENANCE = {
    "authorization_ref", "classification", "lineage_id", "retention_policy",
    "source_version", "reference_time",
}


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digest(value: Any) -> str:
    return "sha256:" + hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def convert_value(value: float, from_unit: str, to_unit: str) -> tuple[float, str | None]:
    if from_unit == to_unit:
        return float(value), None
    factor = UNIT_CONVERSIONS.get((from_unit, to_unit))
    if factor is None:
        raise ValueError("unit conversion is not approved")
    return float(value) * factor, f"{from_unit}->{to_unit}"


def _require_timestamp(value: str, field: str) -> None:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be RFC3339") from exc
    if parsed.tzinfo is None:
        raise ValueError(f"{field} must include timezone")


def build_evidence_envelope(record: dict[str, Any], *, received_at: str,
                            adapter_version: str = "argus-gateway/v1",
                            allowed_hosts: set[str] | None = None) -> dict[str, Any]:
    missing = sorted(REQUIRED_PROVENANCE - set(record))
    if missing:
        raise ValueError("missing provenance fields: " + ", ".join(missing))
    if record["classification"] not in CLASSIFICATIONS:
        raise ValueError("unsupported classification")
    source_type = str(record.get("source_type", "synthetic"))
    if source_type not in SOURCE_TYPES:
        raise ValueError("unsupported source_type")
    if record.get("authorization_ref") in {None, "", "unverified"}:
        raise ValueError("authorization_ref is required")
    _require_timestamp(record["observed_at"], "observed_at")
    _require_timestamp(record["reference_time"], "reference_time")
    _require_timestamp(received_at, "received_at")
    source_url = str(record.get("source_url", f"synthetic://{record['source_id']}"))
    if source_type == "public_web":
        parsed = urlparse(source_url)
        hosts = {str(host).casefold() for host in (allowed_hosts or set())}
        if parsed.scheme != "https" or not parsed.hostname or parsed.hostname.casefold() not in hosts:
            raise ValueError("public_web source is not an allowed HTTPS host")
    if len(str(record.get("excerpt", ""))) > 10000:
        raise ValueError("excerpt exceeds limit")
    envelope = {
        "schema": SCHEMA,
        "source_id": str(record["source_id"]),
        "evidence_id": str(record.get("evidence_id", record["record_id"])),
        "query_id": str(record.get("query_id", "gateway-run")),
        "source_type": source_type,
        "source_url": source_url,
        "title": str(record.get("title", record["metric"])),
        "excerpt": str(record.get("excerpt", f"{record['metric']}={record['value']} {record['unit']}")),
        "payload_digest": digest(record),
        "observed_at": str(record["observed_at"]),
        "received_at": received_at,
        "adapter_version": adapter_version,
        "classification": str(record["classification"]),
        "scope": {"region": str(record.get("region", "")), "purpose": str(record["purpose"])},
        "status": "unverified" if record["classification"] != "synthetic" else "synthetic",
        "limitations": list(record.get("limitations", ["source authenticity not independently established"])),
        "provenance": {key: record[key] for key in sorted(REQUIRED_PROVENANCE)},
        "external_effect": "none",
    }
    return envelope


def project_review_case(anomaly: dict[str, Any], *, evidence_ids: list[str], run_id: str,
                        policy_version: str, reviewer: str | None = None,
                        counter_evidence_ids: list[str] | None = None) -> dict[str, Any]:
    return {
        "schema": "apophis.review-case/v1",
        "case_id": "case_" + hashlib.sha256(canonical(anomaly).encode()).hexdigest()[:16],
        "claim": f"{anomaly['metric']} deviates from its declared baseline.",
        "evidence_ids": sorted(set(evidence_ids)),
        "counter_evidence_ids": sorted(set(counter_evidence_ids or [])),
        "evaluator_run_id": run_id,
        "policy_version": policy_version,
        "reviewer": reviewer,
        "review_state": "pending_human_review",
        "plausibility": "open_not_decidable",
        "limitations": ["anomaly signal does not establish cause or impact"],
        "operational_effect": "none",
    }


def run_gateway(records: list[dict[str, Any]], *, as_of: str, received_at: str,
                run_id: str, policy: dict[str, Any]) -> dict[str, Any]:
    result = process_records(
        records,
        as_of=as_of,
        stale_after_seconds=policy["stale_after_seconds"],
        anomaly_threshold=policy["anomaly_threshold"],
        minimum_baseline_size=policy["minimum_baseline_size"],
        baseline_window_seconds=policy.get("baseline_window_seconds"),
    )
    envelopes = [build_evidence_envelope(record, received_at=received_at,
                                         allowed_hosts=set(policy.get("allowed_hosts", [])))
                 for record in records]
    evidence_by_record = {record["record_id"]: envelope["evidence_id"]
                          for record, envelope in zip(records, envelopes)}
    cases = [project_review_case(anomaly, evidence_ids=[evidence_by_record[anomaly["record_id"]]],
                                 run_id=run_id, policy_version=policy["version"])
             for anomaly in result["anomalies"]]
    return {"schema": "apophis.ace-recon-gateway-result/v1", "run_id": run_id,
            "policy_version": policy["version"], "evidence": envelopes,
            "processing": result, "review_cases": cases, "operational_effect": "none"}


class ReplayStore:
    """In-memory synthetic replay store; production persistence remains a release gate."""

    def __init__(self):
        self._runs: dict[str, dict[str, Any]] = {}

    def record(self, run_id: str, input_records: list[dict[str, Any]], result: dict[str, Any]) -> str:
        if run_id in self._runs:
            raise ValueError("run_id already exists")
        entry = {"run_id": run_id, "input_digest": digest(input_records), "result": result}
        self._runs[run_id] = entry
        return entry["input_digest"]

    def replay(self, run_id: str, input_records: list[dict[str, Any]]) -> dict[str, Any]:
        entry = self._runs.get(run_id)
        if entry is None:
            raise KeyError("run_id not found")
        if digest(input_records) != entry["input_digest"]:
            raise ValueError("replay input digest mismatch")
        return entry["result"]
