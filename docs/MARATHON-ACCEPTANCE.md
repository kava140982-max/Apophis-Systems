# Marathon-Abnahme

| Arbeitspaket | Artefakt | Abnahme |
|---|---|---|
| Kanonisches Repository | GitHub `main`, lokale Baseline, Backup-Script | Commit und Manifest reproduzierbar |
| Rollenmatrix | `ops/SECURITY-OPERATIONS.md` | Owner, Security, TEVV, Incident und Release getrennt |
| Deployment-Härtung | Docker Compose, K3s-Manifeste | keine Klartext-Credentials, keine `latest`-Tags, Restricted Defaults |
| CI | `.github/workflows/ci.yml` | Tests, Schema-, Secret-, Dependency-, SAST-, Container- und Provenance-Gates |
| Evidence/Provenance | `schemas/apophis-provenance-v1.schema.json` | Entity/Activity/Agent und Ableitung formal beschrieben |
| Incident | `schemas/apophis-incident-v1.schema.json` | Quarantäne, Widerruf, Recovery und Lessons Learned strukturiert |
| Red Team | `fixtures/adversarial/` | 10 synthetische Szenarien: Baseline, Replay, Konflikt, Kollusion, Clock, Poisoning, Evasion, Tool, Extraction, Availability |
| Runbooks | `ops/SECURITY-OPERATIONS.md` | Backup/Restore, Quarantäne und Key-Revocation als Schritte dokumentiert |

`implemented` bedeutet hier: im Repository vorhanden und durch den lokalen Testlauf belegt. Es ist keine Zertifizierung und kein Produktionsfreigabesiegel.
