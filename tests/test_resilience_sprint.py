from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from apophis_platform.adversarial_lab import run_directory, run_scenario
from apophis_platform.degradation import determine_mode
from apophis_platform.integrity import payload_digest, sign_envelope, verify_envelope
from apophis_platform.ontology import OntologyProjection


class ResilienceSprintTests(unittest.TestCase):
    def test_signature_and_payload_digest_are_distinct_controls(self):
        envelope = {"schema": "apophis.ingestion-envelope/v1", "evidence_id": "e1", "source_id": "s", "source_sequence": 1, "nonce": "n", "observed_at": "2026-12-20T12:00:00Z", "payload": {"value": 1}}
        envelope["payload_digest"] = payload_digest(envelope["payload"])
        envelope["signature"] = sign_envelope(envelope, "k")
        verdict = verify_envelope(envelope, key="k")
        self.assertEqual(verdict["disposition"], "accepted")
        envelope["payload"]["value"] = 2
        self.assertEqual(verify_envelope(envelope, key="k")["disposition"], "quarantined")
        self.assertIn("payload_digest_mismatch", verify_envelope(envelope, key="k")["errors"])

    def test_missing_digest_is_quarantined_even_with_valid_signature(self):
        envelope = {"schema": "apophis.ingestion-envelope/v1", "evidence_id": "e1", "source_id": "s", "source_sequence": 1, "nonce": "n", "observed_at": "2026-12-20T12:00:00Z", "payload": {"value": 1}}
        envelope["signature"] = sign_envelope(envelope, "k")
        verdict = verify_envelope(envelope, key="k")
        self.assertEqual(verdict["disposition"], "quarantined")
        self.assertIn("payload_digest_required_or_malformed", verdict["errors"])

    def test_unsupported_schema_is_quarantined(self):
        envelope = {"schema": "evil.envelope/v1", "evidence_id": "e1", "source_id": "s", "source_sequence": 1, "nonce": "n", "observed_at": "2026-12-20T12:00:00Z", "payload": {"value": 1}}
        envelope["payload_digest"] = payload_digest(envelope["payload"])
        envelope["signature"] = sign_envelope(envelope, "k")
        verdict = verify_envelope(envelope, key="k")
        self.assertEqual(verdict["disposition"], "quarantined")
        self.assertIn("unsupported_schema", verdict["errors"])

    def test_revoked_key_is_quarantined(self):
        envelope = {"schema": "apophis.ingestion-envelope/v1", "evidence_id": "e1", "source_id": "s", "source_sequence": 1, "nonce": "n", "observed_at": "2026-12-20T12:00:00Z", "payload": {"value": 1}}
        envelope["payload_digest"] = payload_digest(envelope["payload"])
        envelope["signature"] = sign_envelope(envelope, "k")
        verdict = verify_envelope(envelope, key="k", key_status="revoked")
        self.assertEqual(verdict["disposition"], "quarantined")
        self.assertIn("verification_key_not_active", verdict["errors"])
        self.assertFalse(verdict["identity_authenticated"])

    def test_tool_and_secret_payloads_are_quarantined(self):
        for payload in ({"tool_call": {"name": "network"}}, {"secret": "synthetic-secret"}):
            envelope = {"schema": "apophis.ingestion-envelope/v1", "evidence_id": "e1", "source_id": "s", "source_sequence": 1, "nonce": "n", "observed_at": "2026-12-20T12:00:00Z", "payload": payload}
            envelope["payload_digest"] = payload_digest(payload)
            envelope["signature"] = sign_envelope(envelope, "k")
            verdict = verify_envelope(envelope, key="k")
            self.assertEqual(verdict["disposition"], "quarantined")
            self.assertIn("forbidden_capability_or_secret_in_payload", verdict["errors"])

    def test_replay_is_quarantined(self):
        result = self._fixture("01_replay.json")
        self.assertTrue(result["passed"])
        self.assertEqual(sum(v["disposition"] == "quarantined" for v in result["verdicts"]), 1)

    def test_clock_skew_degrades_without_claiming_normality(self):
        result = self._fixture("04_clock_spoof.json")
        self.assertTrue(result["passed"])
        self.assertEqual(result["degradation"]["mode"], "degraded_data")
        self.assertEqual(result["verdicts"][0]["disposition"], "quarantined")
        self.assertIn("clock_skew_exceeds_limit", result["verdicts"][0]["errors"])

    def test_shared_lineage_is_a_graph_conflict(self):
        result = self._fixture("03_collusion.json")
        self.assertTrue(result["passed"])
        self.assertTrue(any(c["type"] == "shared_lineage" for c in result["conflicts"]))
        self.assertEqual(result["degradation"]["mode"], "conflicted_evidence")

    def test_scope_conflict_is_visible(self):
        result = self._fixture("02_signed_conflict.json")
        self.assertTrue(any(c["type"] == "scope_conflict" for c in result["conflicts"]))
        self.assertEqual(result["degradation"]["mode"], "conflicted_evidence")

    def test_ontology_is_append_only(self):
        graph = OntologyProjection()
        graph.ingest_envelope({"schema": "apophis.ingestion-envelope/v1", "evidence_id": "e1", "source": {"source_id": "s1", "source_version": "v1"}, "status": "unverified", "class": "simulated", "observed_at": "2026-12-20T12:00:00Z", "received_at": "2026-12-20T12:00:01Z", "payload_digest": "a" * 64, "metadata": {"location_scope": "fixture", "lineage_id": "l1"}})
        before = graph.export()
        graph.ingest_envelope({"schema": "apophis.ingestion-envelope/v1", "evidence_id": "e2", "source": {"source_id": "s2", "source_version": "v1"}, "status": "unverified", "class": "simulated", "observed_at": "2026-12-20T12:00:01Z", "received_at": "2026-12-20T12:00:02Z", "payload_digest": "b" * 64, "metadata": {"location_scope": "fixture", "lineage_id": "l1"}})
        self.assertEqual(graph.nodes["Evidence:e1"]["payload_digest"], "a" * 64)
        self.assertEqual(len(graph.export()["event_digests"]), len(before["event_digests"]) + 1)

    def test_full_lab_report_passes(self):
        report = run_directory(ROOT / "fixtures" / "adversarial")
        self.assertTrue(report["passed"])
        self.assertEqual(len(report["results"]), 10)

    def _fixture(self, name: str):
        fixture = json.loads((ROOT / "fixtures" / "adversarial" / name).read_text())
        return run_scenario(fixture)


if __name__ == "__main__":
    unittest.main()
