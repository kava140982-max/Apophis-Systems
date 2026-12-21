# Operations- und Readiness-Gates

Der aktuelle Marathonstand ist `synthetic_demo_ready`, nicht `production_ready`.

| Gate | Status | Nachweis / Restarbeit |
|---|---|---|
| KMS/HSM | `planned` | Adaptervertrag, Rotation, Widerruf und kein lokaler Produktionsfallback |
| Append-only Audit | `partial` | Apophis-Kern vorhanden; Gateway-Events müssen dauerhaft angebunden werden |
| Backup/Restore | `planned` | Restore-Test mit Evidence, Policy und Replay-Manifest |
| Secret Management | `planned` | Secrets außerhalb von Repository und Fixtures; Secret Store vor Live-Betrieb |
| Security Review | `planned` | unabhängige Prüfung vor autorisierten sensiblen Daten |
| Live Connector | `disabled` | keine Aktivierung im Marathonstand |
| Operative Aktion | `disabled` | `external_effect: none`, keine Commands oder Aktoren |

## Pilotstufen

1. `synthetic`: lokale Fixtures, kein Netzwerk.
2. `authorized_public`: nur schriftlich erlaubte öffentliche Quellen mit Allowlist, Zweck, Rate-/Größenlimit und Retention.
3. `restricted_review_only`: sensible oder hochriskante Daten nur nach separatem Data-, Security-, Domain- und Legal-Review. Keine operative Aktion.

Ein Übergang zwischen Stufen ist ein Release-Gate. Er geschieht nicht durch eine Konfigurationsänderung allein.
