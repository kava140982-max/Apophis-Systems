import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from evidence_gateway import (ReplayStore, build_evidence_envelope, convert_value,
                              project_review_case, run_gateway)


class EvidenceGatewayTests(unittest.TestCase):
    def setUp(self):
        self.records = json.loads((ROOT / "fixtures/records.synthetic.json").read_text(encoding="utf-8"))
        for record in self.records:
            record["evidence_id"] = "evidence-" + record["record_id"]
            record.update({
                "purpose": "synthetic-resilience-review",
                "authorization_ref": "fixture-authorization",
                "classification": "synthetic",
                "lineage_id": "lineage-fixture",
                "retention_policy": "test-only",
                "source_version": "fixture-v1",
                "reference_time": "2026-12-21T12:00:00Z",
            })
        self.policy = json.loads((ROOT / "argus-recon-policy-v1.json").read_text(encoding="utf-8"))

    def test_gateway_builds_evidence_and_review_case(self):
        result = run_gateway(self.records, as_of="2026-12-21T12:00:00Z", received_at="2026-12-21T12:00:01Z", run_id="run-1", policy=self.policy)
        self.assertEqual(result["operational_effect"], "none")
        self.assertEqual(len(result["evidence"]), 5)
        self.assertEqual(len(result["review_cases"]), 1)
        self.assertEqual(result["review_cases"][0]["review_state"], "pending_human_review")
        self.assertEqual(result["review_cases"][0]["evidence_ids"], ["evidence-r-004"])

    def test_missing_provenance_fails_closed(self):
        broken = dict(self.records[0])
        broken.pop("authorization_ref")
        with self.assertRaisesRegex(ValueError, "authorization_ref"):
            build_evidence_envelope(broken, received_at="2026-12-21T12:00:01Z")

    def test_unit_conversion_requires_approved_pair(self):
        self.assertEqual(convert_value(1, "mm/s", "um/s"), (1000.0, "mm/s->um/s"))
        with self.assertRaisesRegex(ValueError, "approved"):
            convert_value(1, "rpm", "mm/s")

    def test_public_web_requires_allowlisted_https_host(self):
        public = dict(self.records[0], source_type="public_web", source_url="https://allowed.example/report", classification="public")
        self.assertEqual(build_evidence_envelope(public, received_at="2026-12-21T12:00:01Z", allowed_hosts={"allowed.example"})["source_type"], "public_web")
        with self.assertRaisesRegex(ValueError, "allowed HTTPS"):
            build_evidence_envelope(dict(public, source_url="http://allowed.example/report"), received_at="2026-12-21T12:00:01Z", allowed_hosts={"allowed.example"})
        with self.assertRaisesRegex(ValueError, "allowed HTTPS"):
            build_evidence_envelope(public, received_at="2026-12-21T12:00:01Z", allowed_hosts={"other.example"})

    def test_unknown_type_and_timestamp_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "source_type"):
            build_evidence_envelope(dict(self.records[0], source_type="arbitrary_target"), received_at="2026-12-21T12:00:01Z")
        with self.assertRaisesRegex(ValueError, "RFC3339"):
            build_evidence_envelope(dict(self.records[0], observed_at="not-a-time"), received_at="2026-12-21T12:00:01Z")

    def test_replay_is_deterministic_and_detects_poisoning(self):
        store = ReplayStore()
        result = {"schema": "synthetic", "operational_effect": "none"}
        store.record("run-1", self.records, result)
        self.assertEqual(store.replay("run-1", self.records), result)
        poisoned = [dict(self.records[0], value=9999.0)] + self.records[1:]
        with self.assertRaisesRegex(ValueError, "digest"):
            store.replay("run-1", poisoned)

    def test_review_case_contains_counter_evidence_slot(self):
        case = project_review_case({"metric": "vibration_rms", "record_id": "r-1"}, evidence_ids=["e-1"], run_id="run-1", policy_version="v1", counter_evidence_ids=["e-2"])
        self.assertEqual(case["counter_evidence_ids"], ["e-2"])
        self.assertEqual(case["operational_effect"], "none")


if __name__ == "__main__":
    unittest.main()
