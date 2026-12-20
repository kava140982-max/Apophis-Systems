# Apophis European Platform — Build 0.2

Dieser Build setzt alle zehn Arbeitspakete des Fahrplans als lokalen, synthetischen Evidence-/Review-Kern um.

## Ausführen

```bash
cd /home/ubuntu/work/apophis-masterplan/european-platform
python3 -m unittest discover -s tests -v
python3 scripts/build_v02.py
python3 scripts/build_v02.py --check-only
```

## Umgesetzte Arbeitspakete

1. Claim-/ReviewCase-Vertrag: `schemas/apophis-claim-review-v1.schema.json`
2. Erklärbare Plausibility Engine: `src/apophis_platform/plausibility.py`
3. Evidence-Qualitätsgates: `src/apophis_platform/contracts.py`
4. CI: `.github/workflows/ci.yml`
5. Händler-Preis-Pilot: `data/pilot/price-snapshot.synthetic.json` und `pilots.py`
6. Gegen-Evidenz und Quellenabhängigkeit: `plausibility.py`
7. Rollen und Freigaben: `governance.py`, `config/governance-v1.json`
8. Föderierte synthetische Simulation: `federation.py`
9. Threat Model und Nicht-Ziele: `config/threat-model-v1.json`
10. Souveränitäts-/Portabilitätsmatrix: `config/sovereignty-matrix-v1.json`
11. Nordstern-Modularchitektur: `config/nordstern-v1.json` mit acht zivilen Modulen, Basis-/Ereignis-/Cross-Modul-Layern und standardbezogenen Designhinweisen.
12. Data Intake & Heuristik: `config/ingestion-registry-v1.json`, `src/apophis_platform/ingestion.py`, `src/apophis_platform/heuristics.py` und `docs/DATA-INGESTION-AND-HEURISTICS.md`.
13. Adapter-SDK und Synthetic-First-Conformance: `config/adapters-v1.json`, `src/apophis_platform/adapters.py`, `scripts/run_adapter_conformance.py` und `docs/ADAPTER-IMPLEMENTATION-PLAN.md`.
14. Go A+B: `internal/ingest`, `cmd/apophis-loadtest`, `go.mod` und `docs/GO-A-B-PLAN.md`; bounded queue, Backpressure, Latenzen und Replay.
15. Live-API-Register: 29 Quellen aus dem bereitgestellten Paket, Statusmapping, Sync-Tiers und serverseitige Aktivierungsgates.
16. Produktfamilie: `config/product-family-v1.json`, Aether Core sowie Nyx Intelligence, Aegis Assurance, Atlas Response und Hermes Markets; `dashboard_status: not_built`.

Alle Ausgaben haben `external_effect: none`. Die Pilotdaten sind synthetisch und begründen weder Rechtskonformität, Zertifizierung, Marktvalidierung noch Produktionsreife. Die lokale Gesamtsuite besteht mit 24/24 Tests; für die neuen Adapterdaten bleibt `plausibility: not_run`.

Der Nordstern wird als Design- und Priorisierungsrahmen verwendet. Die genannten Quellen und Standards sind keine bereits aktivierten Konnektoren; Live-Datenzugriff erfordert später jeweils Rechteprüfung, Adaptervertrag, Aktualitätsregeln, Datenschutz-/Sicherheitsprüfung und menschliche Review.

Die Plausibilitätsstufen werden für neue Adapterdaten erst nach bestandenem Synthetic-First-Lauf entwickelt bzw. angewendet. Der Adapter-Conformance-Report trägt daher ausdrücklich `plausibility: not_run`.
