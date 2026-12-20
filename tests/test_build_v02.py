from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from apophis_platform.contracts import validate_claim, validate_evidence
from apophis_platform.federation import simulate_federated_exchange
from apophis_platform.governance import authorize_review
from apophis_platform.pilots import run_price_pilot
from apophis_platform.plausibility import assess_claim


class BuildV02Tests(unittest.TestCase):
    def test_two_corroborated_sources_are_plausible(self):
        evidence = [
            {"evidence_id": "a", "source": {"source_id": "one"}, "class": "measured", "status": "corroborated", "observed_at": "2026-12-19T09:00:00Z", "limitations": []},
            {"evidence_id": "b", "source": {"source_id": "two"}, "class": "measured", "status": "corroborated", "observed_at": "2026-12-19T10:00:00Z", "limitations": []},
        ]
        result = assess_claim("test", evidence, scope={"region":"EU/DE", "as_of":"2026-12-20", "domain":"test"})
        self.assertEqual(result["plausibility"], "Plausibel")
        self.assertEqual(validate_claim(result), [])

    def test_disputed_evidence_is_visible_as_counter_evidence(self):
        evidence = [{"evidence_id":"x", "source":{"source_id":"one"}, "class":"measured", "status":"disputed", "observed_at":"2026-12-19T10:00:00Z", "limitations":["fixture"]}]
        result = assess_claim("test", evidence, scope={"region":"EU/DE", "as_of":"2026-12-20", "domain":"test"})
        self.assertEqual(result["plausibility"], "Widerlegt im geprüften Scope")
        self.assertEqual(result["contra_evidence"], ["x"])

    def test_evidence_contract_fails_closed(self):
        errors = validate_evidence({"evidence_id":"bad", "class":"measured", "status":"corroborated", "received_at":"bad", "limitations":[]})
        self.assertIn("source_id_required", errors)
        self.assertIn("invalid:received_at", errors)
        self.assertIn("limitations_required", errors)

    def test_price_pilot_never_has_external_effect(self):
        rows = json.loads((ROOT / "data/pilot/price-snapshot.synthetic.json").read_text())
        report = run_price_pilot(rows)
        self.assertEqual(report["operational_effect"], "none")
        self.assertEqual(len(report["results"]), 2)

    def test_federation_denies_wrong_purpose_and_supports_exit(self):
        report = simulate_federated_exchange([
            {"record_id":"ok", "owner":"a", "purpose":"synthetic-resilience", "classification":"synthetic", "consent":True, "payload_digest":"a"*64},
            {"record_id":"no", "owner":"b", "purpose":"other", "classification":"synthetic", "consent":True, "payload_digest":"b"*64},
        ])
        self.assertEqual([r["record_id"] for r in report["accepted"]], ["ok"])
        self.assertEqual([r["record_id"] for r in report["rejected"]], ["no"])
        self.assertTrue(report["exit_test"]["exportable"])

    def test_governance_requires_separation_and_security_owner_for_high_risk(self):
        denied = authorize_review({"decision_scope":"military", "operational_effect":"none"}, {"analyst":"a", "approver":"a"})
        self.assertFalse(denied["authorized"])
        self.assertIn("segregation_of_duties_violation", denied["reasons"])
        self.assertIn("security_owner_required", denied["reasons"])


if __name__ == "__main__":
    unittest.main()
