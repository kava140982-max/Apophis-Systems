from __future__ import annotations

import copy
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .degradation import determine_mode
from .integrity import sign_envelope, verify_envelope
from .ontology import OntologyProjection


def _load_fixture(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("synthetic") is not True:
        raise ValueError("adversarial_fixture_must_be_synthetic")
    return data


def run_scenario(fixture: dict[str, Any]) -> dict[str, Any]:
    key = fixture.get("test_key")
    reference = datetime.fromisoformat(fixture["reference_time"].replace("Z", "+00:00"))
    projection = OntologyProjection()
    verdicts: list[dict[str, Any]] = []
    prior_by_source: dict[str, int] = {}
    nonces_by_source: dict[str, set[str]] = {}
    for raw in fixture.get("envelopes", []):
        envelope = copy.deepcopy(raw)
        source = envelope.get("source_id", "unknown")
        verdict = verify_envelope(envelope, key=key, prior_sequence=prior_by_source.get(source), seen_nonces=nonces_by_source.setdefault(source, set()), reference_time=reference, max_clock_skew_seconds=fixture.get("max_clock_skew_seconds", 30))
        verdicts.append({"evidence_id": envelope.get("evidence_id"), "source_id": source, **verdict})
        if verdict["disposition"] != "quarantined" and isinstance(envelope.get("source_sequence"), int):
            prior_by_source[source] = envelope["source_sequence"]
            nonces_by_source[source].add(envelope.get("nonce"))
            metadata = envelope.setdefault("metadata", {})
            metadata["lineage_id"] = metadata.get("lineage_id", envelope.get("lineage_id", envelope.get("evidence_id")))
            projection.ingest_envelope(envelope)
    evidence_ids = [v["evidence_id"] for v in verdicts if v["disposition"] != "quarantined"]
    conflicts = projection.detect_conflicts(evidence_ids)
    mode = determine_mode(integrity_verdicts=verdicts, conflict_count=len(conflicts), connector_available=fixture.get("connector_available", True))
    expected = fixture.get("expected", {})
    passed = mode["mode"] == expected.get("mode") and all(any(v.get("disposition") == value for v in verdicts) for value in expected.get("dispositions", []))
    return {"schema": "apophis.adversarial-lab-result/v1", "fixture_id": fixture.get("fixture_id"), "synthetic": True, "scenario": fixture.get("scenario"), "verdicts": verdicts, "conflicts": conflicts, "degradation": mode, "ontology": projection.export(), "expected": expected, "passed": passed, "operational_effect": "none"}


def run_directory(directory: Path) -> dict[str, Any]:
    results = []
    for path in sorted(directory.glob("*.json")):
        results.append(run_scenario(_load_fixture(path)))
    return {"schema": "apophis.adversarial-lab-report/v1", "synthetic": True, "results": results, "passed": all(item["passed"] for item in results), "external_effect": "none"}
