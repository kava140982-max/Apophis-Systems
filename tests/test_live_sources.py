from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from apophis_platform.live_sources import normalize_check, registry_health


class LiveSourceTests(unittest.TestCase):
    def test_import_preserves_source_status_but_disables_activation(self):
        check = json.loads((ROOT / "data/live-apis/API-CHECK-2026-12-20.json").read_text(encoding="utf-8"))
        registry = normalize_check(check)
        self.assertEqual(len(registry["sources"]), 29)
        self.assertEqual(registry["live_activation"], "disabled")
        self.assertEqual(registry["external_effect"], "none")
        self.assertEqual(registry["plausibility"], "not_run")
        self.assertEqual(registry["summary"]["unavailable"], 2)
        self.assertEqual(registry["summary"]["not_configured"], 1)

    def test_health_never_claims_live_enabled(self):
        check = json.loads((ROOT / "data/live-apis/API-CHECK-2026-12-20.json").read_text(encoding="utf-8"))
        health = registry_health(normalize_check(check))
        self.assertEqual(health["live_enabled_count"], 0)
        self.assertEqual(health["plausibility"], "not_run")


if __name__ == "__main__":
    unittest.main()
