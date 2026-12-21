# Operations- und Readiness-Gates

Der aktuelle Marathonstand ist `synthetic_security_ready`, nicht `production_ready`.

| Gate | Status | Nachweis / Restarbeit |
|---|---|---|
| KMS/HSM | `partial` | `src/key_provider.py` definiert fail-closed Adaptergrenze; echter KMS/HSM-Connector, Rotation und Widerruf offen |
| Append-only Audit | `verified_synthetic` | `AuditReplayStore` mit Hash-Kette und Tenant-/Principal-Feldern; produktiver Store offen |
| Backup/Restore | `verified_synthetic` | SQLite-Backup und isolierter Restore-Test vorhanden; verschlüsseltes Produktionsbackup offen |
| Secret Management | `synthetic_only` | Testsecret wird nur zur Laufzeit injiziert; kein Secret im Repository; produktiver Secret Store offen |
| Authentifizierung / Autorisierung | `verified_synthetic` | signierte synthetische Tokens, Scope- und Issuer-/Audience-Prüfung, serverseitige Entscheidung |
| Mandantenisolation | `verified_synthetic` | Tenant-Kontext aus Principal, Cross-Tenant-Negativtests und Audit-Sichtfilter |
| Release-Verifier | `verified_synthetic` | fail-closed Pilotstufenprüfung mit Test-, Audit- und Operational-Effect-Gates |
| Security Review | `planned` | unabhängige Prüfung vor autorisierten sensiblen Daten |
| Live Connector | `disabled` | keine Aktivierung im Marathonstand |
| Operative Aktion | `disabled` | `external_effect: none`, keine Commands oder Aktoren |

## Pilotstufen

1. `synthetic`: lokale Fixtures, kein Netzwerk.
2. `authorized_public`: nur schriftlich erlaubte öffentliche Quellen mit Allowlist, Zweck, Rate-/Größenlimit und Retention.
3. `restricted_review_only`: sensible oder hochriskante Daten nur nach separatem Data-, Security-, Domain- und Legal-Review. Keine operative Aktion.

Ein Übergang zwischen Stufen ist ein Release-Gate. Er geschieht nicht durch eine Konfigurationsänderung allein.
