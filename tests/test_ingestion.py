from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from apophis_platform.heuristics import cross_modal_alignment, robust_anomaly, source_diversity, temporal_proximity
from apophis_platform.ingestion import receive, receive_batch


class IngestionTests(unittest.TestCase):
    def test_valid_multimodal_record_is_received_without_execution(self):
        item = receive({"record_id":"r1", "source_id":"sensor-a", "family":"acoustic_vibration", "modality":"seismic", "observed_at":"2026-12-20T11:59:00Z", "payload":{"value":2.1}, "classification":"synthetic", "class":"measured", "metadata":{"unit":"mm/s"}})
        self.assertEqual(item["status"], "unverified")
        self.assertFalse(item["payload_execution"])
        self.assertEqual(item["external_effect"], "none")

    def test_missing_unit_and_unauthorized_input_fail_closed(self):
        item = receive({"record_id":"r2", "source_id":"sensor-a", "family":"physical_chemical_biological", "modality":"gas", "observed_at":"2026-12-20T11:59:00Z", "payload":{}, "classification":"sensitive", "class":"measured"}, authorized=False)
        self.assertEqual(item["status"], "not_assessable")
        self.assertIn("unit_required", item["validation_errors"])
        self.assertIn("authorization_denied", item["validation_errors"])

    def test_duplicate_digest_is_rejected(self):
        base = {"source_id":"s", "family":"temporal_event", "modality":"log", "observed_at":"2026-12-20T11:59:00Z", "payload":{"x":1}, "classification":"internal", "class":"measured", "metadata":{"event_type":"warning", "location_scope":"region"}}
        batch = receive_batch([{**base, "record_id":"a"}, {**base, "record_id":"b"}])
        self.assertEqual(batch["rejected"], 2)
        self.assertTrue(batch["duplicate_digests"])

    def test_heuristics_are_explainable_and_non_probabilistic(self):
        env = [
            {"evidence_id":"a", "source":{"source_id":"1"}, "family":"temporal_event", "status":"unverified", "observed_at":"2026-12-20T11:59:00Z", "metadata":{"nordstern_domain":"environment_hydrology"}},
            {"evidence_id":"b", "source":{"source_id":"2"}, "family":"electromagnetic_optical", "status":"unverified", "observed_at":"2026-12-20T12:01:00Z", "metadata":{"nordstern_domain":"geo_space"}},
            {"evidence_id":"c", "source":{"source_id":"3"}, "family":"temporal_event", "status":"unverified", "observed_at":"2026-12-20T12:03:00Z", "metadata":{"nordstern_domain":"civil_signals_media"}},
        ]
        self.assertEqual(len(temporal_proximity(env)), 3)
        self.assertEqual(source_diversity(env)["source_count"], 3)
        self.assertEqual(cross_modal_alignment(env)["status"], "aligned_for_review")
        self.assertTrue(robust_anomaly([10, 10, 10, 100])["not_probability"])


if __name__ == "__main__":
    unittest.main()
