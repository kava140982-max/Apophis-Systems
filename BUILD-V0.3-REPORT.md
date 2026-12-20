# Build 0.3 — Verifikationsbericht

## Ergebnis

Der lokale Build-0.3-Lauf wurde mit synthetischen Fixtures ausgeführt. Python besteht mit **31/31 Tests**. Die Go-Tests bestehen mit `go test ./...`. Der Build-Report wurde erzeugt.

| Fixture | Code-Einstufung | Review-Status | Synthese |
|---|---|---|---|
| `hydrology_positive.json` | `Plausibel` | `allowed` | ausgeführt |
| `hydrology_contra.json` | `Offen / nicht entscheidbar` | `allowed` | herabgestuft ausgeführt |
| `hydrology_fail_closed.json` | nicht assessable | `not_assessable` | nicht ausgeführt |

Alle Artefakte tragen `synthetic: true` beziehungsweise eine synthetische Limitierung. Alle Review-Ausgaben tragen `operational_effect: none`; Payload-Ausführung und externe Aktionen sind deaktiviert.

## Implementierte Bereiche

Chronos prüft TTL und Zeitordnung deterministisch mit injizierter Referenzzeit. Die neutrale Muse-Schnittstelle nutzt ausschließlich einen lokalen deterministischen Provider. Die Anti-Eskalationsprüfung blockiert eine Erhöhung der Code-Einstufung. Replay lädt ein gespeichertes Synthese-Artefakt ohne erneuten Provider-Aufruf. Das Hydrologie-Modul prüft Einheiten, Scope, Quellenvielfalt, Zeitfenster und Gegen-Evidenz. Die Store-Schicht trennt fünf logische Stores und stellt InMemory-/FileStore bereit. Docker-Compose- und k3s-Profile enthalten die vorgesehenen Dienste und Isolationsregeln.

## Nicht getestet / bekannte Grenzen

Docker und kubectl waren in der Sandbox nicht installiert; der Compose-Stack und die k3s-Ressourcen wurden deshalb nicht gestartet. JSON-, Python- und Node-Syntax wurden geprüft. Die Wirksamkeit von NetworkPolicies muss in einer konkreten CNI-Umgebung getestet werden. PostgreSQL/MinIO sind nur Infrastrukturprofile; die Python-Fachlogik verwendet im Testlauf lokale Stores. Es wurden keine realen Daten, Live-APIs oder externen Modelle verwendet.
