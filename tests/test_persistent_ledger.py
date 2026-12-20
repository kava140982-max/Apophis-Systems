from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from apophis_platform.assurance_hardening import KeyRing  # noqa: E402
from apophis_platform.persistent_ledger import LedgerConflict, PersistentAuditLedger, RecoveryQuarantine  # noqa: E402


class PersistentLedgerTests(unittest.TestCase):
    def setUp(self):
        self.keys = KeyRing()
        self.keys.create("audit-anchor-prototype")
        self.event = {
            "event_id": "evt-1",
            "run_id": "run-1",
            "tenant_id": "local-synthetic",
            "event_type": "evidence.accepted",
            "actor_id": "assurance-core",
            "purpose": "synthetic-assurance",
            "payload_digest": "sha256:" + "1" * 64,
            "occurred_at": "2026-12-20T12:00:00+00:00",
            "observed_at": "2026-12-20T12:00:01+00:00",
            "external_effect": "none",
        }

    def test_append_is_persistent_hash_chained_and_recoverable(self):
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp) / "ledger.sqlite"
            with PersistentAuditLedger(db, keyring=self.keys) as ledger:
                first = ledger.append_event(self.event, request_id="req-1")
                second = dict(self.event, event_id="evt-2")
                ledger.append_event(second, request_id="req-2")
                anchor = ledger.create_checkpoint()
                self.assertEqual(first["prior_hash"], "genesis")
                self.assertEqual(anchor["last_seq"], 2)
                self.assertTrue(ledger.verify_integrity()["valid"])
            with PersistentAuditLedger(db, keyring=self.keys) as restarted:
                recovery = restarted.recover()
                self.assertEqual(recovery["state"], "READY")
                self.assertEqual(recovery["last_committed_seq"], 2)

    def test_retry_after_response_loss_is_idempotent(self):
        with PersistentAuditLedger(keyring=self.keys) as ledger:
            with self.assertRaises(ConnectionError):
                ledger.append_event(self.event, request_id="req-loss", failpoint="after_commit_before_response")
            self.assertEqual(ledger.count_events(), 1)
            retry = ledger.append_event(self.event, request_id="req-loss")
            self.assertEqual(retry["event_id"], "evt-1")
            self.assertEqual(ledger.count_events(), 1)

    def test_crash_before_commit_rolls_back(self):
        with PersistentAuditLedger(keyring=self.keys) as ledger:
            with self.assertRaises(RuntimeError):
                ledger.append_event(self.event, request_id="req-crash", failpoint="before_commit")
            self.assertEqual(ledger.count_events(), 0)
            ledger.append_event(self.event, request_id="req-crash")
            self.assertEqual(ledger.count_events(), 1)

    def test_request_id_cannot_bind_two_payloads(self):
        with PersistentAuditLedger(keyring=self.keys) as ledger:
            ledger.append_event(self.event, request_id="req-1")
            with self.assertRaises(LedgerConflict):
                ledger.append_event(dict(self.event, event_id="evt-other"), request_id="req-1")

    def test_append_only_trigger_rejects_update_and_delete(self):
        with PersistentAuditLedger(keyring=self.keys) as ledger:
            ledger.append_event(self.event, request_id="req-1")
            with self.assertRaises(Exception):
                ledger.conn.execute("UPDATE ledger_events SET purpose='changed'")
            with self.assertRaises(Exception):
                ledger.conn.execute("DELETE FROM ledger_events")

    def test_tamper_causes_recovery_quarantine(self):
        with PersistentAuditLedger(keyring=self.keys) as ledger:
            ledger.append_event(self.event, request_id="req-1")
            ledger.conn.execute("PRAGMA writable_schema = 0")
            ledger.conn.execute("UPDATE ledger_events SET event_json = replace(event_json, 'synthetic-assurance', 'tampered')") if False else None
            # Triggers prevent normal mutation. Simulate storage corruption through the test harness.
            ledger.conn.execute("DROP TRIGGER ledger_events_no_update")
            ledger.conn.execute("UPDATE ledger_events SET event_json = replace(event_json, 'synthetic-assurance', 'tampered')")
            with self.assertRaises(RecoveryQuarantine):
                ledger.recover()

    def test_tampered_checkpoint_signature_fails_verification(self):
        with PersistentAuditLedger(keyring=self.keys) as ledger:
            ledger.append_event(self.event, request_id="req-1")
            ledger.create_checkpoint()
            ledger.conn.execute("DROP TRIGGER checkpoints_no_update")
            ledger.conn.execute("UPDATE ledger_checkpoints SET segment_hash = replace(segment_hash, 'a', 'b')")
            self.assertFalse(ledger.verify_integrity()["valid"])


if __name__ == "__main__":
    unittest.main()
