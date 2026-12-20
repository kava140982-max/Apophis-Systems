from __future__ import annotations

import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from apophis_platform.chronos import evaluate_staleness
from apophis_platform.muse import DeterministicSyntheticMuse, MuseSynthesizer, PolicyViolationError
from apophis_platform.modules.atlas_hydrology import evaluate
from apophis_platform.stores import LogicalStores


class BuildV03Tests(unittest.TestCase):
    def test_chronos_marks_stale_deterministically(self):
        env = {"observed_at": "2026-12-20T12:00:00Z", "status": "unverified", "limitations": []}
        result = evaluate_staleness(env, 60, datetime(2026, 12, 20, 12, 2, tzinfo=timezone.utc))
        self.assertEqual(result["status"], "stale")
        self.assertEqual(result["chronos"]["age_seconds"], 120.0)

    def test_muse_cannot_escalate(self):
        class EscalatingProvider(DeterministicSyntheticMuse):
            def synthesize(self, input_artifact):
                result = super().synthesize(input_artifact)
                result["output_plausibility"] = "Plausibel"
                return result
        with self.assertRaises(PolicyViolationError):
            MuseSynthesizer(EscalatingProvider()).synthesize({"input_plausibility": "Offen / nicht entscheidbar", "evidence_refs": ["e1"]})

    def test_positive_fixture_is_allowed_and_synthetic(self):
        result = self._run_fixture("hydrology_positive.json", 3600)
        self.assertEqual(result["status"], "allowed")
        self.assertEqual(result["code_evaluation"]["plausibility"], "Plausibel")
        self.assertEqual(result["policy"]["operational_effect"], "none")

    def test_contra_fixture_is_downgraded(self):
        result = self._run_fixture("hydrology_contra.json", 3600)
        self.assertEqual(result["status"], "allowed")
        self.assertEqual(result["code_evaluation"]["plausibility"], "Offen / nicht entscheidbar")
        self.assertTrue(result["code_evaluation"]["contra_evidence"])
        self.assertEqual(result["muse"]["output_plausibility"], "Offen / nicht entscheidbar")

    def test_fail_closed_fixture_skips_muse(self):
        result = self._run_fixture("hydrology_fail_closed.json", 3600)
        self.assertEqual(result["status"], "not_assessable")
        self.assertIsNone(result["muse"])
        self.assertEqual(result["policy"]["decision"], "DENIED")

    def test_replay_is_identical_without_provider_call(self):
        source = DeterministicSyntheticMuse()
        synth = MuseSynthesizer(source)
        input_artifact = {"input_plausibility": "Plausibel", "evidence_refs": ["e1"], "claim": "test"}
        artifact = synth.synthesize(input_artifact)
        replayed = MuseSynthesizer.replay(MuseSynthesizer.serialize(artifact))
        self.assertEqual(artifact, replayed)

    def test_five_logical_stores_exist(self):
        stores = LogicalStores()
        self.assertEqual(set(stores.NAMES), {"raw_evidence_store", "normalized_envelope_store", "ontology_store", "replay_store", "audit_store"})

    def _run_fixture(self, filename: str, ttl: int):
        fixture = json.loads((ROOT / "fixtures" / "atlas" / filename).read_text(encoding="utf-8"))
        reference = datetime.fromisoformat(fixture["reference_time"].replace("Z", "+00:00"))
        return evaluate(fixture["envelopes"], reference_time=reference, ttl_seconds=ttl)


if __name__ == "__main__":
    unittest.main()
