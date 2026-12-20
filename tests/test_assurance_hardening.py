from __future__ import annotations

import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from apophis_platform.assurance_hardening import (  # noqa: E402
    ApprovalLedger,
    AuditChain,
    KeyRing,
    bounded_json,
    safe_path,
    sign_evidence,
    verify_evidence,
)


class AssuranceHardeningTests(unittest.TestCase):
    def setUp(self):
        self.keys = KeyRing()
        self.key = self.keys.create("test-key-1")
        self.base = {
            "schema": "apophis.ingestion-envelope/v1",
            "source_id": "synthetic-source",
            "evidence_id": "ev-1",
            "source_sequence": 1,
            "nonce": "nonce-1",
            "payload": {"value": 42, "classification": "synthetic"},
        }

    def test_ed25519_signature_and_payload_recalculation(self):
        signed = sign_evidence(self.base, self.keys, self.key.key_id)
        self.assertTrue(verify_evidence(signed, self.keys)["accepted"])
        tampered = json.loads(json.dumps(signed))
        tampered["payload"]["value"] = 43
        self.assertIn("payload_digest_mismatch", verify_evidence(tampered, self.keys)["errors"])

    def test_replay_sequence_nonce_and_revocation_fail_closed(self):
        signed = sign_evidence(self.base, self.keys, self.key.key_id)
        self.assertTrue(verify_evidence(signed, self.keys, seen_nonces={"other"})["accepted"])
        self.assertIn("nonce_replay", verify_evidence(signed, self.keys, seen_nonces={"nonce-1"})["errors"])
        self.assertIn("sequence_replay_or_regression", verify_evidence(signed, self.keys, prior_sequence=1)["errors"])
        self.keys.revoke(self.key.key_id)
        self.assertIn("signature_invalid", verify_evidence(signed, self.keys)["errors"])

    def test_invalid_envelope_type_fails_closed_without_exception(self):
        result = verify_evidence(["not", "an", "envelope"], self.keys)
        self.assertFalse(result["accepted"])
        self.assertIn("invalid_envelope_type", result["errors"])

    def test_rotation_keeps_old_key_distinguishable(self):
        new = self.keys.rotate("test-key-2")
        self.assertNotEqual(self.key.public_key_b64, new.public_key_b64)
        self.assertEqual({r["status"] for r in self.keys.records()}, {"active"})

    def test_approval_binds_actor_purpose_payload_and_is_one_shot(self):
        ledger = ApprovalLedger()
        payload = {"mode": "simulation", "value": 7}
        ledger.propose("action-1", "capability:review", "agent-a", "synthetic-review", payload)
        with self.assertRaisesRegex(ValueError, "separation"):
            ledger.approve("action-1", "agent-a")
        ledger.approve("action-1", "reviewer-b")
        self.assertFalse(ledger.consume("action-1", {"mode": "simulation", "value": 8})["accepted"])
        self.assertTrue(ledger.consume("action-1", payload)["accepted"])
        self.assertFalse(ledger.consume("action-1", payload)["accepted"])

    def test_approval_consume_is_atomic_under_parallel_calls(self):
        ledger = ApprovalLedger()
        payload = {"mode": "simulation", "value": 9}
        ledger.propose("action-race", "capability:review", "agent-a", "synthetic-review", payload)
        ledger.approve("action-race", "reviewer-b")
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: ledger.consume("action-race", payload)["accepted"], range(32)))
        self.assertEqual(sum(results), 1)

    def test_audit_chain_detects_mutation_and_duplicate(self):
        chain = AuditChain()
        chain.append({"event_id": "e1", "decision": "deny"})
        chain.append({"event_id": "e2", "decision": "allow_simulation"})
        self.assertTrue(chain.verify())
        with self.assertRaisesRegex(ValueError, "duplicate"):
            chain.append({"event_id": "e2", "decision": "deny"})
        chain._events[0]["event"]["decision"] = "allow"
        self.assertFalse(chain.verify())
        with self.assertRaisesRegex(ValueError, "tampered"):
            chain.append({"event_id": "e3"})

    def test_bounded_input_and_path_security(self):
        with self.assertRaisesRegex(ValueError, "too_large"):
            bounded_json(b"{}", max_bytes=1)
        with self.assertRaisesRegex(ValueError, "nesting"):
            bounded_json(b'[[[[[1]]]]]', max_depth=2)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "allowed").mkdir()
            self.assertEqual(safe_path(root, "allowed/file.json"), root / "allowed/file.json")
            with self.assertRaisesRegex(ValueError, "traversal"):
                safe_path(root, "../escape")
            (root / "link").symlink_to(root / "allowed", target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "symlink"):
                safe_path(root, "link/file.json")


if __name__ == "__main__":
    unittest.main()
