import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from processing_pipeline import process_records
from evidence_gateway import build_evidence_envelope


class ResilienceEdgeTests(unittest.TestCase):
    def setUp(self):
        self.base = json.loads((ROOT / "fixtures/records.synthetic.json").read_text(encoding="utf-8"))[0]
        self.base.update({"purpose": "synthetic-review", "authorization_ref": "fixture", "classification": "synthetic", "lineage_id": "l1", "retention_policy": "test", "source_version": "v1", "reference_time": "2026-12-21T12:00:00Z"})

    def test_future_clock_skew_is_not_assessable(self):
        result = process_records([dict(self.base, observed_at="2026-12-21T12:01:00Z")], as_of="2026-12-21T12:00:00Z")
        self.assertEqual(result["records"][0]["status"], "not_assessable")
        self.assertEqual(result["anomalies"], [])

    def test_schema_change_missing_required_record_field_fails_closed(self):
        broken = dict(self.base)
        del broken["unit"]
        with self.assertRaisesRegex(ValueError, "unit"):
            process_records([broken], as_of="2026-12-21T12:00:00Z")

    def test_source_collision_does_not_change_digest_identity(self):
        a = build_evidence_envelope(dict(self.base, record_id="a", source_id="same-source"), received_at="2026-12-21T12:00:01Z")
        b = build_evidence_envelope(dict(self.base, record_id="b", source_id="same-source", value=11), received_at="2026-12-21T12:00:01Z")
        self.assertNotEqual(a["payload_digest"], b["payload_digest"])

    def test_oversized_excerpt_is_not_silently_accepted(self):
        with self.assertRaisesRegex(ValueError, "excerpt"):
            build_evidence_envelope(dict(self.base, excerpt="x" * 10001), received_at="2026-12-21T12:00:01Z")


if __name__ == "__main__":
    unittest.main()
