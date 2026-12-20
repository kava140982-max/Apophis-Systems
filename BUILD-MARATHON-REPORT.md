# Apophis Systems — Marathon-Report

## Durchgeführt

Der Marathon hat den leeren GitHub-Stand als kanonisches Repository initialisiert und den Aether-Core-Resilience-Stand auf `main` aufgebaut. Rollen, Runbooks, Provenance, Incident-Schema, CI-Gates und zehn synthetische Red-Team-Szenarien sind im Repository enthalten.

## Lokale Ergebnisse

- Python: **42/42 Tests bestanden**.
- Go: `go test ./...` bestanden.
- JSON-/Fixture-/Schema-Syntax: bestanden.
- Security-Gate: bestanden.
- Dependency-Audit mit `pip-audit`: keine bekannten Schwachstellen.
- SAST mit Bandit: keine High-Severity-/High-Confidence-Befunde. Low-/Medium-Hinweise zu absichtlich begrenzten Subprozess-/HTTP-Eingängen bleiben sichtbar und sind vor einem externen Connectorbetrieb separat zu reviewen.
- Release-Provenance-Manifest: erzeugt.
- Backup-Manifest: erzeugt und per SHA-256 gehasht.

## Neue Red-Team-Abdeckung

Die Matrix umfasst nun Baseline, Replay, signierten Scope-Konflikt, gemeinsame Lineage, Clock-Spoofing, Payload-Poisoning, Schema-Evasion, Tool-Parameter-Missbrauch, Secret-Extraction und Connector-Ausfall.

Tool-/Credential-artige Payload-Schlüssel führen zu Quarantäne. Widerrufene Schlüssel führen zu Quarantäne und `identity_authenticated: false`. Connector-Ausfall führt zu `disconnected` ohne Annahme aktueller digitaler Evidenz.

## Vertrauenskettensprint — 2026-12-20

Die sechs vom Auftrag geforderten Bereiche wurden lokal zusammengeführt:

1. **Technische Sicherheit:** bounded JSON-/Payload-Größen, Nesting-/Item-Limits, Fail-closed Parsing und symlink-/traversal-sichere Pfade.
2. **Kryptografische Härtung:** Ed25519-Signaturen, eindeutige Key-IDs, aktive/revokierte Schlüssel, Rotation, Payload-Digest-Neuberechnung sowie Nonce-/Sequenz-Replay-Prüfung.
3. **Governance:** Capability und Authority bleiben getrennt; Proposal → Approval → einmaliger simulierter Consume bindet Actor, Zweck, Ablauf und Payload-Hash. Selbstfreigabe und Wiederverwendung werden abgelehnt.
4. **Integration:** Go-Queue-Überlastung ist bounded und sichtbar; der bestehende Container-/Kubernetes-Stand bleibt non-root, no-new-privileges, read-only und network-restricted.
5. **Adversarial/Resilience:** Mutation, ungültige Signatur, Replay, Key-Widerruf, Audit-Manipulation, Duplicate-Event, Path-Traversal, Symlink-Escape, Input-Limits und Queue-Overflow regressiv getestet.
6. **Nachweisbarkeit:** Tests, JSON-Reports und `build/release-manifest.json` werden maschinenlesbar erzeugt; positive Ergebnisse bleiben auf `external_effect: none` bzw. `simulated_execution_only` begrenzt.

Zusatznachweise dieses Laufs: Python **50/50** Tests, Go `go test ./...`, `go vet ./...`, Schema-/Build-/Security-/Resilienz-Gates bestanden; bounded Go-Lasttest mit 10.000 synthetischen Events und Queue 16 erzeugte sichtbar Backpressure-Rejections ohne Blockierung und ohne externe Wirkung.

## CI-Hardening-Fix

Der erste Lauf nach dem Marathoncommit war rot, weil der Workflow die in `requirements.txt` deklarierte Laufzeitabhängigkeit `cryptography` nicht vor den Unit-Tests installierte. Das ist in `.github/workflows/ci.yml` behoben: Projektabhängigkeiten werden nun separat vor Audit-Werkzeugen und Testausführung installiert. Zusätzlich fail-closed `verify_evidence()` bei Nicht-Dictionary-/nicht kanonisch serialisierbaren Eingaben, und `ApprovalLedger.consume()` ist durch eine interne Sperre atomar gegen parallele Doppelverwendung geschützt. Die neuen Regressionen sind Bestandteil der 50/50-Suite.

## Deploymentstatus

PostgreSQL ist mit einem verifizierten OCI-Digest gepinnt. MinIO ist nur versioniert getaggt, weil in der Arbeitsumgebung kein verifizierbarer Digest der offiziellen Registry abgerufen werden konnte. Die internen Aether-Images benötigen nach dem signierten Build ebenfalls Digests. Diese drei Punkte bleiben Release-Gates und werden nicht als erledigt behauptet.

## Noch nicht ausgeführt

- Kein Docker-Build, weil Docker in dieser Sandbox nicht installiert ist.
- Kein Kubernetes-Apply und kein Cluster-Test.
- Kein öffentlicher Release oder Tag.
- Keine realen Daten, Credentials, Live-Konnektoren oder externen Aktionen.
- Kein unabhängiger kryptografischer Review, kein KMS/HSM-Key-Lifecycle, kein Kubernetes-Apply und kein HIL-/Hardware-/Sensor-/SafeStop-Nachweis. MinIO und interne Images bleiben bis zu verifizierten OCI-Digests Release-Gates.
