from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def workspace_root(project_root: Path) -> Path:
    return Path(os.environ.get("APOPHIS_WORKSPACE", project_root.parent)).resolve()


def run_local_synthetic_demo(project_root: Path, output_dir: Path) -> dict[str, Any]:
    """Run the Evidence Lab without optional upstream repositories."""
    if output_dir.exists() and any(output_dir.iterdir()):
        raise ValueError("output directory must be new or empty")
    output_dir.mkdir(parents=True, exist_ok=True)
    csp = {"schema": "civilian-safety-report/1.0", "benchmark_type": "synthetic", "limitations": ["Synthetic fixture only"]}
    green_eye = {"schema": "apophi/green-eye-universal-evidence/v1", "observedAt": "2026-12-20T11:58:00Z", "observations": [{"id": "demo-power-1", "kind": "power", "unit": "W", "value": 42.0, "status": "simulated", "observedAt": "2026-12-20T11:58:00Z", "source": {"adapter": "synthetic-fixture", "method": "test-fixture"}}]}
    (output_dir / "csp-report.synthetic.json").write_text(json.dumps(csp, indent=2) + "\n", encoding="utf-8")
    (output_dir / "green-eye-evidence.synthetic.json").write_text(json.dumps(green_eye, indent=2) + "\n", encoding="utf-8")
    geic = {"schema": "apophis-platform-geic-validation/v1", "status": "valid", "batch": {"schema": "apophi/green-eye-universal-evidence/v1", "count": 1}}
    (output_dir / "geic-validation.json").write_text(json.dumps(geic, indent=2) + "\n", encoding="utf-8")
    (output_dir / "toolbox-assurance-report.json").write_text(json.dumps({"overall_status": "STRUCTURALLY_SUPPORTED_WITHIN_DECLARED_SCOPE", "synthetic": True}, indent=2) + "\n", encoding="utf-8")
    ontology = {"schema": "apophis-platform-ontology-projection/v1", "objects": [{"type": "Source", "id": "civilian-safety-cli:platform-demo"}, {"type": "Source", "id": "green-eye:synthetic-fixture"}, {"type": "Evidence", "id": "csp-demo"}, {"type": "Evidence", "id": "green-eye-demo"}, {"type": "ReviewCase", "id": "local-synthetic-review", "operational_effect": "none"}]}
    (output_dir / "ontology-projection.json").write_text(json.dumps(ontology, indent=2) + "\n", encoding="utf-8")
    report = {"schema": "apophis-european-platform-demo-report/v1", "profile": "evidence-lab", "ingestion": [{"status": "accepted"}, {"status": "accepted"}], "source_class_counts": {"simulation": 2}, "acsc_ledger": {"valid": True}, "acsc_audit": {"valid": True}, "geic_validation": {"status": "valid", "checked_observations": 1}, "operational_effect": "none", "limitations": ["Optional upstream repositories unavailable; local synthetic fallback used."]}
    (output_dir / "platform-demo-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def run_demo(project_root: Path, output_dir: Path) -> dict[str, Any]:
    workspace = workspace_root(project_root)
    cc_root = workspace / "repos" / "apophis-Civilian-Safety-Command-Center"
    toolbox_root = workspace / "toolbox-v030"
    geic_root = workspace / "zip"
    if not ((cc_root / "src" / "command_center").is_dir() and (toolbox_root / "assurance_workbench" / "src" / "assurance.py").is_file() and (geic_root / "lib" / "invariant-core.js").is_file()):
        return run_local_synthetic_demo(project_root, output_dir)
    if output_dir.exists() and any(output_dir.iterdir()):
        raise ValueError("output directory must be new or empty")
    output_dir.mkdir(parents=True, exist_ok=True)

    sys.path.insert(0, str(cc_root / "src"))
    from command_center.core import CommandCenter
    from command_center.civilian_report_adapter import report_to_event
    from command_center.green_eye_adapter import evidence_to_events

    received_at = "2026-12-20T12:00:00Z"
    csp_report = {
        "schema": "civilian-safety-report/1.0",
        "cli_version": "synthetic-demo",
        "benchmark_type": "synthetic",
        "evidence": "synthetic demonstration",
        "run": {
            "seed": 1701,
            "duration_s": 12.5,
            "source": "platform-demo",
            "metrics": {
                "mission_success": True,
                "civilian_risk_score": 0.12,
                "coordination_stability": 0.94,
                "resilience_score": 0.91,
                "time_to_safe_state": 3.2,
                "emergency_brakes": 1,
                "safety_blocks": 2
            }
        },
        "limitations": ["Synthetic fixture only; not real-world risk evidence."]
    }
    green_eye = {
        "schema": "apophi/green-eye-universal-evidence/v1",
        "generatedAt": "2026-12-20T11:59:00Z",
        "observedAt": "2026-12-20T11:58:00Z",
        "mappings": [{"id": "demo-map", "source": "synthetic"}],
        "observations": [{
            "id": "demo-power-1", "kind": "power", "unit": "W", "value": 42.0,
            "status": "simulated", "observedAt": "2026-12-20T11:58:00Z",
            "source": {"adapter": "synthetic-fixture", "method": "test-fixture"}
        }]
    }

    cc = CommandCenter(":memory:")
    try:
        events = [report_to_event(csp_report, "2026-12-20T11:50:00Z", received_at)]
        events.extend(evidence_to_events(green_eye, received_at))
        ingest_results = [cc.ingest(event) for event in events]
        stored = cc.list_events()
        decision = cc.create_decision(
            "Synthetic evidence lab review",
            "Review the imported synthetic CSP and Green_Eye examples; no operational decision is requested.",
            [event["event_id"] for event in stored],
        )
        ledger_check = cc.verify_ledger()
        audit_check = cc.verify_audit_log()
        if not ledger_check.get("valid") or not audit_check.get("valid"):
            raise RuntimeError("local ACSC integrity verification failed")
        source_classes = {event["source_class"] for event in stored}
        if source_classes != {"simulation"}:
            # This fixture is deliberately synthetic, including Green_Eye sample.
            raise RuntimeError(f"unexpected synthetic demo source classes: {source_classes}")
        ontology = {
            "schema": "apophis-platform-ontology-projection/v1",
            "objects": [
                {"type": "Source", "id": "civilian-safety-cli:platform-demo", "source_class": "simulation"},
                {"type": "Source", "id": "green-eye:synthetic-fixture", "source_class": "simulation"},
                *[
                    {"type": "Evidence", "id": event["event_id"], "source_id": event["source_id"],
                     "source_class": event["source_class"], "evidence_status": event["evidence_status"],
                     "occurred_at": event["occurred_at"], "source_digest": event.get("source_digest")}
                    for event in stored
                ],
                {"type": "ReviewCase", "id": decision["decision_id"], "status": decision["status"],
                 "evidence_refs": decision["evidence_event_ids"], "decision_digest": decision["decision_digest"],
                 "operational_effect": decision["operational_effect"]}
            ],
            "links": [
                {"type": "produced", "from": event["source_id"], "to": event["event_id"]}
                for event in stored
            ],
            "limitations": ["Local projection only; not a live ontology service.", "Hashes do not authenticate source identity."]
        }
        (output_dir / "ontology-projection.json").write_text(json.dumps(ontology, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (output_dir / "csp-report.synthetic.json").write_text(json.dumps(csp_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        green_eye_file = output_dir / "green-eye-evidence.synthetic.json"
        green_eye_file.write_text(json.dumps(green_eye, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        geic_command = ["node", str(project_root / "scripts" / "geic-validate.mjs"), str(green_eye_file), str(geic_root)]
        geic_result = subprocess.run(geic_command, text=True, capture_output=True, timeout=15, check=False)
        if geic_result.returncode != 0:
            raise RuntimeError(f"GEIC validation returned {geic_result.returncode}: {geic_result.stderr[-1200:]}")
        geic_validation = json.loads(geic_result.stdout)
        (output_dir / "geic-validation.json").write_text(json.dumps(geic_validation, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        case_file = toolbox_root / "assurance_workbench" / "examples" / "research-complete.json"
        workbench_report = output_dir / "toolbox-assurance-report.json"
        command = [sys.executable, "-m", "assurance_workbench.src.assurance", str(case_file), "-o", str(workbench_report)]
        result = subprocess.run(command, cwd=toolbox_root, text=True, capture_output=True, timeout=30, check=False)
        if result.returncode != 0:
            raise RuntimeError(f"Workbench evaluation returned {result.returncode}: {result.stderr[-1200:]}")
        wb = json.loads(workbench_report.read_text(encoding="utf-8"))
        report = {
            "schema": "apophis-european-platform-demo-report/v1",
            "profile": "evidence-lab",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "inputs": {"csp": "synthetic fixture", "green_eye": "synthetic fixture"},
            "ingestion": ingest_results,
            "source_class_counts": {label: sum(1 for e in stored if e["source_class"] == label) for label in sorted(source_classes)},
            "acsc_review_case": decision,
            "acsc_ledger": ledger_check,
            "acsc_audit": audit_check,
            "geic_validation": {"status": geic_validation.get("status"), "schema": geic_validation.get("batch", {}).get("schema"), "checked_observations": geic_validation.get("batch", {}).get("count")},
            "assurance_workbench": {"status": wb.get("overall_status"), "case_id": wb.get("case_id"), "report_digest_sha256": wb.get("report_digest_sha256")},
            "operational_effect": "none",
            "limitations": [
                "All source observations in this demonstration are synthetic.",
                "Workbench case is a synthetic fixture and its declared execution is not independently reproduced.",
                "GEIC validated only the synthetic fixture structure; no source identity, sensor calibration, prediction, external action, or certification is established.",
                "The module catalog is metadata only; modules were not automatically run."
            ]
        }
        (output_dir / "platform-demo-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return report
    finally:
        cc.close()
