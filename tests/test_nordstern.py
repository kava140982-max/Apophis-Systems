from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from apophis_platform.nordstern import nordstern_summary, validate_nordstern


class NordsternTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads((ROOT / "config/nordstern-v1.json").read_text(encoding="utf-8"))

    def test_eight_modules_are_design_only_and_fail_closed(self):
        self.assertEqual(validate_nordstern(self.config), [])
        summary = nordstern_summary(self.config)
        self.assertEqual(summary["module_count"], 8)
        self.assertEqual(summary["external_effect"], "none")

    def test_cross_module_example_requires_three_domains(self):
        required = self.config["cross_module_example"]["required_evidence"]
        self.assertEqual(set(required), {"environment_hydrology", "geo_space", "civil_signals_media"})


if __name__ == "__main__":
    unittest.main()
