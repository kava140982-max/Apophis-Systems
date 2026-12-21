import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from export_adapter import export_evidence


class ExportAdapterTests(unittest.TestCase):
    def setUp(self):
        self.item = json.loads((ROOT / "fixtures/evidence.synthetic.json").read_text(encoding="utf-8"))

    def test_exports_envelope_without_external_effect(self):
        out = export_evidence(self.item, received_at="2026-12-21T12:00:03Z")
        self.assertEqual(out["schema"], "apophis.ace-recon-evidence/v1")
        self.assertEqual(out["external_effect"], "none")
        self.assertTrue(out["payload_digest"].startswith("sha256:"))

    def test_missing_purpose_fails_closed(self):
        self.item["scope"] = {"region": "DE"}
        with self.assertRaisesRegex(ValueError, "purpose"):
            export_evidence(self.item)

    def test_public_web_requires_https(self):
        self.item.update(source_type="public_web", source_url="http://example.org/report", classification="public", status="unverified")
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            export_evidence(self.item)

    def test_unknown_type_is_rejected(self):
        self.item["source_type"] = "arbitrary_target"
        with self.assertRaises(ValueError):
            export_evidence(self.item)

    def test_no_command_field_is_accepted(self):
        self.item["command"] = "scan"
        out = export_evidence(self.item)
        self.assertNotIn("command", out)
        self.assertEqual(out["external_effect"], "none")


if __name__ == "__main__":
    unittest.main()
