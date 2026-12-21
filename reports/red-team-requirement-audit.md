# Red-Team-Requirement-Audit

## Phase Zero: Target Identification

| Komponente | Vorhanden | Tatsächlich ausführbar | Testnachweis / Beleg |
|---|---:|---:|---|
| Repository / Argus-Recon | Ja | Ja | `integrations/argus-recon`, Commit `a8965e1` |
| Frontend | Nein | Nein | kein Frontend im Target-Scope |
| API/Backend | Teilweise | Ja, lokal | `src/evidence_gateway.py`, `run_gateway` |
| Authentifizierung | Nein | Nein | COMPONENT_NOT_FOUND |
| Autorisierung | Nein | Nein | COMPONENT_NOT_FOUND; `authorization_ref` ist Provenienz, keine Authentifizierung |
| Datenbank | Nein | Nein | ReplayStore ist in-memory |
| Mandantenisolation | Nein | Nein | COMPONENT_NOT_FOUND |
| Audit-Log | Teilweise | Nein dauerhaft | `ReplayStore`, in-memory; OPERATIONS-GATES.md |
| Release-Verifier | Nein | Nein | COMPONENT_NOT_FOUND |
| Freigabegates | Ja, dokumentiert | Teilweise | `OPERATIONS-GATES.md`, Security Gate |
| Tests / Fixtures | Ja | Ja | 24 Argus-Tests; 57 Apophis-Python-Tests |

## Anforderungen

| Anforderung | Status | Ausführbare Evidenz |
|---|---|---|
| Read-only / `external_effect=none` | CONTROL_VERIFIED | Gateway- und Exporttests |
| Provenienzpflichtfelder | CONTROL_VERIFIED | `test_missing_provenance_fails_closed` |
| unbekannte Einheiten ablehnen | CONTROL_VERIFIED | Unit-Test |
| Replay-Digestbindung | CONTROL_VERIFIED | Replay-Poisoning-Test |
| Clock-Skew-Quarantäne | CONTROL_VERIFIED | Resilienztest |
| Excerpt-Größenlimit | CONTROL_VERIFIED | Resilienztest |
| Source-Type-Allowlist | CONTROL_VERIFIED nach Reparatur | neue Regressionstests |
| HTTPS-/Host-Allowlist | CONTROL_VERIFIED nach Reparatur | neue Regressionstests |
| RFC3339-Zeitstempel | CONTROL_VERIFIED nach Reparatur | neue Regressionstests |
| dauerhafte Replay-/Audit-Ablage | NOT_VERIFIED | in-memory-Komponente |
| Auth, Tenant, KMS/HSM, produktiver Verifier | COMPONENT_NOT_FOUND | Target-Scope enthält diese Komponenten nicht |
