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

## Deploymentstatus

PostgreSQL ist mit einem verifizierten OCI-Digest gepinnt. MinIO ist nur versioniert getaggt, weil in der Arbeitsumgebung kein verifizierbarer Digest der offiziellen Registry abgerufen werden konnte. Die internen Aether-Images benötigen nach dem signierten Build ebenfalls Digests. Diese drei Punkte bleiben Release-Gates und werden nicht als erledigt behauptet.

## Noch nicht ausgeführt

- Kein Docker-Build, weil Docker in dieser Sandbox nicht installiert ist.
- Kein Kubernetes-Apply und kein Cluster-Test.
- Kein öffentlicher Release oder Tag.
- Keine realen Daten, Credentials, Live-Konnektoren oder externen Aktionen.
