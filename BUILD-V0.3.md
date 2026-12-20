# Apophis European Platform — Build 0.3

Build 0.3 ergänzt den lokalen Build 0.2 um eine deterministische TTL-Prüfung, eine neutrale Synthese-Schnittstelle mit lokalem Mock-Provider, Replay-Artefakte, fünf logische Store-Verträge, das synthetische Referenzmodul `atlas.hydrology-review` sowie lokale Docker- und k3s-Manifestprofile.

Alle Fixtures in `fixtures/atlas/` sind ausdrücklich synthetisch markiert. Sie sind Ground-Truth-Testeingaben und keine Messwerte. Es werden keine externen LLMs, Live-Konnektoren oder externen Aktionen aufgerufen.

## Verarbeitungskette

```text
Evidence Envelope → Registry/Store → Chronos → Domain Evaluator → Synthese-Artefakt → Policy Gate → ReviewCase
```

Die Synthese-Schicht darf keine Evidenz ergänzen und keine Plausibilitätsstufe erhöhen. Bei Replay wird kein Provider aufgerufen; das gespeicherte Artefakt wird geladen und validiert.

## Verifikation

```bash
cd /home/ubuntu/work/apophis-masterplan/european-platform
PYTHONPATH=src python3 -m unittest discover -s tests -v
go test ./...
PYTHONPATH=src python3 scripts/build_v03.py
```

Der Build erzeugt `build/v0.3/build-report.json` sowie je Fixture ein Ergebnisartefakt. Der Fail-Closed-Fall darf kein Synthese-Artefakt erzeugen.

Der nachgelagerte Resilience Sprint ergänzt die lokale append-only Ontologieprojektion, Integritäts-Gates, Quarantäne und synthetische adversariale Fixtures. Ausführung: `PYTHONPATH=src python3 scripts/run_resilience_sprint.py`.

## Lokale Infrastrukturprofile

```bash
docker compose -f deploy/docker/docker-compose.yml up --build
kubectl apply -k deploy/k3s/
```

Die Images und Kubernetes-Secrets sind Entwicklungsprofile. Vor einem realen Betrieb müssen Images, Secrets, Registry, Persistenz, Backups, CNI-NetworkPolicies, Observability und unabhängige Sicherheitsprüfungen ergänzt werden. Es wird keine Produktionsreife behauptet.
