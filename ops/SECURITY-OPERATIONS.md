# Aether Core — Rollen und Betriebs-Runbooks

## Rollenmatrix

| Funktion | Verantwortlichkeit | Darf freigeben | Stellvertretung |
|---|---|---|---|
| System Owner | Zweck, ODD, Risikotoleranz | Scope- und Modulfreigabe | benennen vor Pilot |
| Security Reviewer | Threat Model, Red Team, Security Gate | Security-Ausnahme | benennen vor Pilot |
| TEVV Lead | Tests, Regression, Revalidation | Evidenzstatus | benennen vor Pilot |
| Data/Ontology Steward | Schemas, Vokabular, Lineage | Schemaänderung | benennen vor Pilot |
| Incident Coordinator | Triage, Quarantäne, Kommunikation | Incident-Status | benennen vor Pilot |
| Legal/Policy Reviewer | Zweck, Datenschutz, Rechtsrahmen | Policy-/Pilotfreigabe | benennen vor Pilot |
| Release Approver | Artefakt, SBOM, Provenance | Release/Deployment | benennen vor Pilot |

Kein einzelner Akteur darf Änderung, Security-Freigabe und Release-Freigabe allein durchführen.

## Backup und Restore

1. Repository, Konfigurationen, Schemas, Fixtures, Reports und Build-Manifeste in einem versionierten Snapshot sichern.
2. Snapshot mit SHA-256 manifestieren und getrennt vom Arbeitsbaum ablegen.
3. Keine Secrets in den Snapshot schreiben. Secret-Referenzen und Rotationstermine separat dokumentieren.
4. Restore in eine isolierte Umgebung durchführen.
5. Manifest, Schema-Versionen, Event-Digests und Testreport nach Restore prüfen.
6. Wiederhergestellte Daten bleiben `revalidation_required`, bis Integrität und Aktualität bestätigt sind.
7. Einen Restore nur nach dokumentierter Freigabe wieder in einen vertrauenswürdigen Status überführen.

## Quarantäne

1. Eingang unverändert als Rohereignis bewahren.
2. Trusted Projection und DecisionBrief-Erzeugung für das Ereignis stoppen.
3. Incident nach `schemas/apophis-incident-v1.schema.json` anlegen.
4. Fehler, Digest, Signaturstatus, Quelle, Sequenz, Nonce, Zeit und Lineage protokollieren.
5. Human Owner und Review-Frist zuweisen.
6. Keine automatische Freigabe durchführen.
7. Nach Review entweder verwerfen, als korrigierte neue Version erneut einspielen oder mit dokumentierter Einschränkung weiterführen.

## Schlüsselwiderruf

1. Schlüsselstatus sofort auf `revoked` setzen.
2. Betroffene Quelle, Zeitfenster, Evidence-IDs und Releases identifizieren.
3. Alle nachweislich mit dem Schlüssel akzeptierten Daten für Revalidation markieren.
4. Connector oder Adapter bis zur Schlüsselrotation deaktivieren.
5. Neuen Schlüssel außerhalb des Repositorys erzeugen und sicher verteilen.
6. Neue Signaturprüfung mit `key_status=active` testen.
7. Alte Daten nicht still überschreiben; Rückruf, Neubewertung und Lessons Learned protokollieren.

## Incident-Abschluss

Ein Incident darf erst geschlossen werden, wenn Containment, Recovery, Vertrauensbewertung der wiederhergestellten Daten, Owner-Review und konkrete Verbesserungstests dokumentiert sind. NIST SP 800-61r3 ordnet diese Arbeit in Govern, Identify, Protect, Detect, Respond und Recover ein.
