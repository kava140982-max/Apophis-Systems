from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from src.apophis_platform.demo import run_demo
from src.apophis_platform.profiles import get_profile, load_profiles
from src.apophis_platform.product_family import family_summary, get_product_line, load_product_family
from src.apophis_platform.registry import catalog_summary, load_registry

ROOT = Path(__file__).resolve().parents[1]


class PlatformTests(unittest.TestCase):
    def test_apophis_product_family_is_fail_closed_and_dashboard_free(self):
        data = load_product_family(ROOT / "config" / "product-family-v1.json")
        self.assertEqual(data["family"]["name"], "Apophis-Systems")
        self.assertEqual(data["core"]["name"], "Aether Core")
        self.assertEqual({line["id"] for line in data["product_lines"]}, {"nyx", "aegis", "atlas", "hermes"})
        self.assertEqual(get_product_line(data, "aegis")["external_actions"], "disabled")
        self.assertEqual(family_summary(data)["dashboard_status"], "not_built")

    def test_complete_toolbox_catalog_is_registered_without_execution(self):
        data = load_registry(ROOT / "registry" / "toolbox-modules.json")
        summary = catalog_summary(data)
        self.assertEqual(summary["count"], 54)
        self.assertEqual(summary["languages"], {"go": 1, "python": 53})
        self.assertEqual(summary["execution_policy"], "catalog-only; no automatic module invocation")

    def test_all_profiles_fail_closed_external_actions(self):
        data = load_profiles(ROOT / "config" / "profiles.json")
        self.assertEqual(len(data["profiles"]), 5)
        for profile in data["profiles"]:
            self.assertEqual(profile["external_actions"], "disabled")
        self.assertEqual(get_profile(data, "evidence-lab")["activation"]["toolbox-modules"], "catalog-only")

    def test_demo_imports_both_artifacts_and_preserves_synthetic_class(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "demo"
            report = run_demo(ROOT, output)
            self.assertEqual(report["profile"], "evidence-lab")
            self.assertEqual(len(report["ingestion"]), 2)
            self.assertEqual(report["source_class_counts"], {"simulation": 2})
            self.assertTrue(report["acsc_ledger"]["valid"])
            self.assertTrue(report["acsc_audit"]["valid"])
            self.assertEqual(report["geic_validation"]["status"], "valid")
            self.assertEqual(report["geic_validation"]["checked_observations"], 1)
            self.assertEqual(report["operational_effect"], "none")
            projection = json.loads((output / "ontology-projection.json").read_text())
            self.assertEqual(len(projection["objects"]), 5)
            self.assertTrue((output / "geic-validation.json").exists())
            self.assertTrue((output / "toolbox-assurance-report.json").exists())

    def test_demo_refuses_nonempty_output_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "demo"
            output.mkdir()
            (output / "keep.txt").write_text("not to be overwritten")
            with self.assertRaises(ValueError):
                run_demo(ROOT, output)
            self.assertEqual((output / "keep.txt").read_text(), "not to be overwritten")

    def test_geic_rejects_incompatible_unit(self):
        invalid = {
            "schema": "apophi/green-eye-universal-evidence/v1",
            "observedAt": "2026-12-20T11:58:00Z",
            "observations": [{
                "id": "bad-unit", "kind": "power", "unit": "kg", "value": 42,
                "status": "simulated", "observedAt": "2026-12-20T11:58:00Z",
                "source": {"adapter": "synthetic-fixture", "method": "test-fixture"}
            }]
        }
        with tempfile.TemporaryDirectory() as temp:
            evidence = Path(temp) / "invalid.json"
            evidence.write_text(json.dumps(invalid))
            result = subprocess.run(
                ["node", str(ROOT / "scripts" / "geic-validate.mjs"), str(evidence), str(ROOT.parent / "zip")],
                capture_output=True, text=True, timeout=10, check=False,
            )
        self.assertEqual(result.returncode, 1)
        self.assertIn('"status":"invalid"', result.stdout)


if __name__ == "__main__":
    unittest.main()
