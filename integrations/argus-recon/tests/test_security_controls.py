import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from audit_store import AuditReplayStore
from key_provider import KmsHsmRequired
from release_verifier import verify_release
from security_controls import (SecurityError, issue_synthetic_token,
                               run_secured_gateway, verify_synthetic_token)


class SecurityControlTests(unittest.TestCase):
    def setUp(self):
        self.secret = "synthetic-only-secret-not-for-production"
        self.token = issue_synthetic_token(subject="reviewer-a", tenant_id="tenant-a",
                                            scopes={"evidence:read"}, secret=self.secret,
                                            now=1000, expires_at=1100)
        self.policy = json.loads((ROOT / "argus-recon-policy-v1.json").read_text())
        self.records = json.loads((ROOT / "fixtures/records.synthetic.json").read_text())
        for record in self.records:
            record.update({"tenant_id": "tenant-a", "purpose": "synthetic-security-test",
                           "authorization_ref": "synthetic-authz", "classification": "synthetic",
                           "lineage_id": "lineage-a", "retention_policy": "test-only",
                           "source_version": "fixture-v1", "reference_time": "2026-12-21T12:00:00Z",
                           "evidence_id": "evidence-" + record["record_id"]})

    def test_token_rejects_tamper_expiry_and_wrong_audience(self):
        with self.assertRaisesRegex(SecurityError, "signature"):
            verify_synthetic_token(self.token[:-1] + "x", secret=self.secret, issuer="argus-synthetic-idp", audience="argus-recon", now=1001)
        with self.assertRaisesRegex(SecurityError, "expired"):
            verify_synthetic_token(self.token, secret=self.secret, issuer="argus-synthetic-idp", audience="argus-recon", now=1100)
        with self.assertRaisesRegex(SecurityError, "issuer or audience"):
            verify_synthetic_token(self.token, secret=self.secret, issuer="wrong", audience="argus-recon", now=1001)

    def test_cross_tenant_and_missing_scope_are_denied(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = AuditReplayStore(Path(tmp) / "audit.db")
            with self.assertRaisesRegex(SecurityError, "tenant"):
                run_secured_gateway(token=self.token, secret=self.secret, records=self.records,
                                    tenant_id="tenant-b", action="evidence:read", policy=self.policy,
                                    as_of="2026-12-21T12:00:00Z", received_at="2026-12-21T12:00:01Z",
                                    run_id="cross-tenant", audit_store=store, now=1001)
            restricted = issue_synthetic_token(subject="reviewer-a", tenant_id="tenant-a", scopes=set(), secret=self.secret, now=1000, expires_at=1100)
            with self.assertRaisesRegex(SecurityError, "scope"):
                run_secured_gateway(token=restricted, secret=self.secret, records=self.records,
                                    tenant_id="tenant-a", action="evidence:read", policy=self.policy,
                                    as_of="2026-12-21T12:00:00Z", received_at="2026-12-21T12:00:01Z",
                                    run_id="missing-scope", audit_store=store, now=1001)

    def test_authorized_run_is_audited_and_chain_restores(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "audit.db"
            backup = Path(tmp) / "audit-backup.db"
            store = AuditReplayStore(db)
            result = run_secured_gateway(token=self.token, secret=self.secret, records=self.records,
                                         tenant_id="tenant-a", action="evidence:read", policy=self.policy,
                                         as_of="2026-12-21T12:00:00Z", received_at="2026-12-21T12:00:01Z",
                                         run_id="run-a", audit_store=store, now=1001)
            self.assertEqual(result["operational_effect"], "none")
            self.assertTrue(store.verify_chain())
            self.assertEqual(store.events(tenant_id="tenant-b"), [])
            store.backup(backup)
            restored = AuditReplayStore(Path(tmp) / "restored.db")
            source = sqlite3.connect(backup)
            target = sqlite3.connect(str(Path(tmp) / "restored.db"))
            source.backup(target)
            target.close(); source.close()
            restored.close()
            restored = AuditReplayStore(Path(tmp) / "restored.db")
            self.assertTrue(restored.verify_chain())
            self.assertEqual(len(restored.events(tenant_id="tenant-a")), 1)

    def test_release_verifier_fails_closed_and_allows_synthetic_only(self):
        summary = {"failed": 0, "not_run": 0, "unknown_statuses": 0}
        blocked = verify_release(policy=self.policy, test_summary=summary,
                                 audit_chain_verified=True, stage="authorized_public")
        self.assertEqual(blocked["decision"], "BLOCKED")
        released = verify_release(policy=self.policy, test_summary=summary,
                                   audit_chain_verified=True, stage="synthetic")
        self.assertEqual(released["decision"], "RELEASE")
        failed = verify_release(policy=self.policy, test_summary={"failed": 1, "not_run": 0, "unknown_statuses": 0},
                                audit_chain_verified=True, stage="synthetic")
        self.assertEqual(failed["decision"], "BLOCKED")

    def test_kms_hsm_boundary_has_no_local_fallback(self):
        provider = KmsHsmRequired()
        with self.assertRaisesRegex(RuntimeError, "KMS/HSM"):
            provider.sign("synthetic-key", b"payload")
        with self.assertRaisesRegex(RuntimeError, "KMS/HSM"):
            provider.rotate("synthetic-key")


if __name__ == "__main__":
    unittest.main()
