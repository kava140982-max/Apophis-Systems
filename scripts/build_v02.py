from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))
from apophis_platform.contracts import validate_claim, validate_evidence
from apophis_platform.federation import simulate_federated_exchange
from apophis_platform.governance import authorize_review
from apophis_platform.pilots import run_price_pilot
from apophis_platform.nordstern import nordstern_summary
from apophis_platform.ingestion import receive_batch
from apophis_platform.heuristics import cross_modal_alignment, robust_anomaly, source_diversity, temporal_proximity
from apophis_platform.adapters import ingest_from_adapter, synthetic_catalog
from apophis_platform.live_sources import normalize_check
from apophis_platform.product_family import family_summary, load_product_family


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def build(check_only=False):
    prices = load(ROOT / "data/pilot/price-snapshot.synthetic.json")
    price_report = run_price_pilot(prices)
    evidence_gate = {row["evidence_id"]: validate_evidence({"evidence_id": row["evidence_id"], "source": {"source_id": row["source_id"]}, "class": row["class"], "status": row["status"], "received_at": "2026-12-20T12:00:00Z", "limitations": row["limitations"]}) for row in prices}
    federation = simulate_federated_exchange([
        {"record_id":"org-a-001","owner":"org-a","purpose":"synthetic-resilience","classification":"synthetic","consent":True,"payload_digest":"a"*64},
        {"record_id":"org-b-001","owner":"org-b","purpose":"unapproved-purpose","classification":"synthetic","consent":True,"payload_digest":"b"*64}
    ])
    governance = authorize_review({"decision_scope":"critical_infrastructure", "operational_effect":"none"}, {"analyst":"a", "domain_reviewer":"b", "data_owner":"c", "security_owner":"d", "approver":"e"})
    nordstern = nordstern_summary(load(ROOT / "config/nordstern-v1.json"))
    intake = receive_batch([
        {"record_id":"hydro-001", "source_id":"synthetic-gauge", "family":"physical_chemical_biological", "modality":"water-level", "observed_at":"2026-12-20T11:59:00Z", "payload":{"value":2.1}, "classification":"synthetic", "class":"measured", "metadata":{"unit":"m", "nordstern_domain":"environment_hydrology"}},
        {"record_id":"geo-001", "source_id":"synthetic-radar", "family":"electromagnetic_optical", "modality":"radar", "observed_at":"2026-12-20T12:01:00Z", "payload":{"backscatter":"fixture"}, "classification":"synthetic", "class":"measured", "metadata":{"sensor_type":"SAR", "unit_or_band":"GHz", "nordstern_domain":"geo_space"}},
        {"record_id":"signal-001", "source_id":"synthetic-alert", "family":"temporal_event", "modality":"warning", "observed_at":"2026-12-20T12:03:00Z", "payload":{"text":"synthetic alert"}, "classification":"synthetic", "class":"review", "metadata":{"event_type":"warning", "location_scope":"region", "nordstern_domain":"civil_signals_media"}}
    ])
    intake_env = intake["envelopes"]
    heuristics = {"temporal_proximity": temporal_proximity(intake_env), "source_diversity": source_diversity(intake_env), "cross_modal_alignment": cross_modal_alignment(intake_env), "robust_anomaly": robust_anomaly([1.0, 1.1, 1.0, 1.2])}
    adapter_source = synthetic_catalog()
    adapter_conformance = ingest_from_adapter(adapter_source)
    live_registry = normalize_check(load(ROOT / "data/live-apis/API-CHECK-2026-12-20.json"))
    product_family = load_product_family(ROOT / "config/product-family-v1.json")
    claim = price_report["results"][0]["assessment"]
    claim_errors = validate_claim(claim)
    report = {"schema":"apophis-platform-build/v0.2", "status":"check-only" if check_only else "built", "work_packages": 10,
              "evidence_gate": evidence_gate, "price_pilot": price_report, "federation": federation, "governance": governance,
              "claim_contract_errors": claim_errors, "nordstern": nordstern, "ingestion": intake, "heuristics": heuristics, "adapter_conformance": {"received": adapter_conformance["received"], "accepted": adapter_conformance["accepted"], "rejected": adapter_conformance["rejected"], "families": sorted({item.get("family") for item in adapter_conformance["envelopes"]}), "plausibility": "not_run"}, "live_sources": {"source_count": len(live_registry["sources"]), "summary": live_registry["summary"], "live_activation": live_registry["live_activation"], "plausibility": live_registry["plausibility"]}, "product_family": family_summary(product_family), "external_effect":"none",
              "limitations":["All pilot and federation inputs are synthetic.", "This build is not a certification or production approval."]}
    if not check_only:
        out = ROOT / "build/v0.2"
        out.mkdir(parents=True, exist_ok=True)
        (out / "platform-build-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (out / "sovereignty-matrix.json").write_text((ROOT / "config/sovereignty-matrix-v1.json").read_text(encoding="utf-8"), encoding="utf-8")
        (out / "threat-model.json").write_text((ROOT / "config/threat-model-v1.json").read_text(encoding="utf-8"), encoding="utf-8")
        (out / "nordstern-summary.json").write_text(json.dumps(nordstern, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (out / "adapter-conformance.json").write_text(json.dumps(report["adapter_conformance"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (out / "live-source-summary.json").write_text(json.dumps(report["live_sources"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (out / "product-family-summary.json").write_text(json.dumps(report["product_family"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    result = build(args.check_only)
    print(json.dumps({"status": result["status"], "work_packages": result["work_packages"], "external_effect": result["external_effect"]}, ensure_ascii=False))
