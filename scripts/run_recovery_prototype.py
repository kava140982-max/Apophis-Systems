from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from apophis_platform.assurance_hardening import KeyRing  # noqa: E402
from apophis_platform.persistent_ledger import PersistentAuditLedger, RecoveryQuarantine  # noqa: E402


def event(event_id: str) -> dict[str, str]:
    return {
        "event_id": event_id,
        "run_id": "recovery-run-1",
        "tenant_id": "local-synthetic",
        "event_type": "recovery.test",
        "actor_id": "recovery-harness",
        "purpose": "synthetic-recovery",
        "payload_digest": "sha256:" + event_id.replace("evt-", "").zfill(64),
        "occurred_at": "2026-12-20T12:00:00+00:00",
        "observed_at": "2026-12-20T12:00:01+00:00",
        "external_effect": "none",
    }


def main() -> int:
    results: list[dict[str, object]] = []
    keys = KeyRing()
    keys.create("audit-anchor-prototype")
    with tempfile.TemporaryDirectory(prefix="apophis-recovery-") as temp:
        db = Path(temp) / "ledger.sqlite"
        with PersistentAuditLedger(db, keyring=keys) as ledger:
            ledger.append_event(event("evt-1"), request_id="req-1")
            ledger.create_checkpoint()
            try:
                ledger.append_event(event("evt-2"), request_id="req-2", failpoint="before_commit")
            except RuntimeError:
                pass
            results.append({"case": "crash_before_commit", "passed": ledger.count_events() == 1})
            try:
                ledger.append_event(event("evt-2"), request_id="req-2", failpoint="after_commit_before_response")
            except ConnectionError:
                pass
            retry = ledger.append_event(event("evt-2"), request_id="req-2")
            results.append({"case": "response_loss_after_commit", "passed": retry["event_id"] == "evt-2" and ledger.count_events() == 2})
        with PersistentAuditLedger(db, keyring=keys) as restarted:
            recovery = restarted.recover()
            results.append({"case": "process_restart", "passed": recovery["state"] == "READY" and recovery["last_committed_seq"] == 2})
            restarted.conn.execute("DROP TRIGGER ledger_events_no_update")
            restarted.conn.execute("UPDATE ledger_events SET event_json = replace(event_json, 'recovery.test', 'tampered')")
            try:
                restarted.recover()
            except RecoveryQuarantine:
                results.append({"case": "tampered_storage_quarantine", "passed": True})
            else:
                results.append({"case": "tampered_storage_quarantine", "passed": False})

    report = {"schema": "apophis.recovery-prototype-report/v1", "synthetic": True, "results": results, "passed": all(bool(item["passed"]) for item in results), "external_effect": "none"}
    out = ROOT / "build" / "recovery-prototype"
    out.mkdir(parents=True, exist_ok=True)
    (out / "recovery-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
