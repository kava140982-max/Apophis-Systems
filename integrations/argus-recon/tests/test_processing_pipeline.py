import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from processing_pipeline import process_records


class ProcessingPipelineTests(unittest.TestCase):
    def setUp(self):
        self.records = json.loads((ROOT / "fixtures/records.synthetic.json").read_text(encoding="utf-8"))

    def test_detects_review_signal_without_operational_effect(self):
        result = process_records(self.records, as_of="2026-12-21T12:00:00Z")
        self.assertEqual(result["schema"], "argus-recon.processing-result/v1")
        self.assertEqual(result["operational_effect"], "none")
        self.assertEqual(len(result["anomalies"]), 1)
        self.assertEqual(result["anomalies"][0]["record_id"], "r-004")
        self.assertEqual(result["anomalies"][0]["review_state"], "pending_human_review")

    def test_stale_records_are_not_used_for_anomaly_baseline(self):
        result = process_records(self.records, as_of="2026-12-22T12:00:00Z", stale_after_seconds=3600)
        self.assertTrue(all(row["status"] == "stale" for row in result["records"]))
        self.assertEqual(result["anomalies"], [])
        self.assertTrue(result["review_required"])

    def test_missing_unit_fails_closed(self):
        broken = [dict(self.records[0], unit="")]
        with self.assertRaisesRegex(ValueError, "unit"):
            process_records(broken, as_of="2026-12-21T12:00:00Z")


if __name__ == "__main__":
    unittest.main()
