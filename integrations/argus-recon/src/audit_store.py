from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


class AuditReplayStore:
    def __init__(self, path: str | Path):
        self.path = str(path)
        self.db = sqlite3.connect(self.path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("""CREATE TABLE IF NOT EXISTS audit_events (
            sequence INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT NOT NULL,
            principal TEXT NOT NULL,
            event_type TEXT NOT NULL,
            run_id TEXT NOT NULL UNIQUE,
            input_digest TEXT NOT NULL,
            result_digest TEXT NOT NULL,
            policy_version TEXT NOT NULL,
            previous_digest TEXT NOT NULL,
            event_digest TEXT NOT NULL UNIQUE
        )""")
        self.db.commit()

    @staticmethod
    def digest(value: Any) -> str:
        return "sha256:" + hashlib.sha256(canonical(value).encode()).hexdigest()

    def append_event(self, *, tenant_id: str, principal: str, event_type: str, run_id: str,
                     input_digest: str, result_digest: str, policy_version: str) -> str:
        if self.db.execute("SELECT 1 FROM audit_events WHERE run_id=?", (run_id,)).fetchone():
            raise ValueError("run_id already audited")
        previous = self.db.execute("SELECT event_digest FROM audit_events ORDER BY sequence DESC LIMIT 1").fetchone()
        previous_digest = previous[0] if previous else "GENESIS"
        body = {"tenant_id": tenant_id, "principal": principal, "event_type": event_type,
                "run_id": run_id, "input_digest": input_digest, "result_digest": result_digest,
                "policy_version": policy_version, "previous_digest": previous_digest}
        event_digest = self.digest(body)
        self.db.execute("INSERT INTO audit_events (tenant_id, principal, event_type, run_id, input_digest, result_digest, policy_version, previous_digest, event_digest) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (*body.values(), event_digest))
        self.db.commit()
        return event_digest

    def events(self, *, tenant_id: str | None = None) -> list[dict[str, Any]]:
        if tenant_id is None:
            rows = self.db.execute("SELECT * FROM audit_events ORDER BY sequence").fetchall()
        else:
            rows = self.db.execute("SELECT * FROM audit_events WHERE tenant_id=? ORDER BY sequence", (tenant_id,)).fetchall()
        return [dict(row) for row in rows]

    def verify_chain(self) -> bool:
        previous = "GENESIS"
        for row in self.db.execute("SELECT * FROM audit_events ORDER BY sequence"):
            if row["previous_digest"] != previous:
                return False
            body = {"tenant_id": row["tenant_id"], "principal": row["principal"], "event_type": row["event_type"],
                    "run_id": row["run_id"], "input_digest": row["input_digest"], "result_digest": row["result_digest"],
                    "policy_version": row["policy_version"], "previous_digest": row["previous_digest"]}
            if self.digest(body) != row["event_digest"]:
                return False
            previous = row["event_digest"]
        return True

    def backup(self, path: str | Path) -> None:
        target = sqlite3.connect(str(path))
        with target:
            self.db.backup(target)
        target.close()

    def close(self) -> None:
        self.db.close()
