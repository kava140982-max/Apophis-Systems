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

    def test_zero_mad_with_constant_baseline_still_flags_outlier(self):
        records = [
            dict(self.records[0], record_id="z-1", value=10.0),
            dict(self.records[0], record_id="z-2", value=10.0),
            dict(self.records[0], record_id="z-3", value=10.0),
            dict(self.records[0], record_id="z-4", value=15.0),
        ]
        result = process_records(records, as_of="2026-12-21T12:00:00Z")
        self.assertEqual([item["record_id"] for item in result["anomalies"]], ["z-4"])
        self.assertEqual(result["anomalies"][0]["baseline_mad"], 0)

    def test_mixed_units_do_not_share_baseline(self):
        records = [
            dict(self.records[0], record_id="u-1", value=10.0, unit="mm/s"),
            dict(self.records[0], record_id="u-2", value=10.0, unit="mm/s"),
            dict(self.records[0], record_id="u-3", value=10.0, unit="mm/s"),
            dict(self.records[0], record_id="u-4", value=1000.0, unit="um/s"),
        ]
        result = process_records(records, as_of="2026-12-21T12:00:00Z")
        self.assertEqual(result["anomalies"], [])

    def test_negative_values_are_supported(self):
        records = [
            dict(self.records[0], record_id="n-1", value=-10.0),
            dict(self.records[0], record_id="n-2", value=-10.1),
            dict(self.records[0], record_id="n-3", value=-9.9),
            dict(self.records[0], record_id="n-4", value=-20.0),
        ]
        result = process_records(records, as_of="2026-12-21T12:00:00Z")
        self.assertEqual([item["record_id"] for item in result["anomalies"]], ["n-4"])

    def test_non_finite_values_fail_closed(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "finite"):
                    process_records([dict(self.records[0], value=value)], as_of="2026-12-21T12:00:00Z")

    def test_invalid_thresholds_fail_closed(self):
        with self.assertRaises(ValueError):
            process_records(self.records, as_of="2026-12-21T12:00:00Z", stale_after_seconds=-1)
        with self.assertRaises(ValueError):
            process_records(self.records, as_of="2026-12-21T12:00:00Z", anomaly_threshold=0)


if __name__ == "__main__":
    unittest.main()
