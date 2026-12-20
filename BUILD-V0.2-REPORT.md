# Build 0.2 — Verifikationsbericht

**Projekt:** Apophis European Platform  
**Stand:** 20.12.2026  
**Scope:** lokaler synthetischer Build, keine Netzwerk- oder externen Aktionspfade

## Ergebnis

- 10/10 Arbeitspakete implementiert.
- 24/24 lokale Python-Tests bestanden.
- `scripts/build_v02.py` erfolgreich im Check-only- und Build-Modus ausgeführt.
- CLI-Befehl `build-v02 --check-only` erfolgreich.
- Lokaler Evidence-Lab-Demo-Fallback erfolgreich.
- Externe Wirkung: `none`.
- Nordstern integriert: 8 zivile Design-only-Module, 3 Layer, 1 Cross-Modul-Beispiel.
- Intake Layer integriert: 3 synthetische multimodale Eingänge empfangen, normalisiert und validiert.
- Heuristiklauf erfolgreich: Zeitnähe, Quellenvielfalt und Cross-Modal-Alignment `aligned_for_review`.
- Adapter-Conformance erfolgreich: 5/5 Datenfamilien synthetisch empfangen und akzeptiert; Plausibilität für diesen neuen Adapterlauf bewusst `not_run`.
- 24/24 lokale Tests bestanden.
- Go-A+B integriert: Go-Unit-Tests grün; 100, 1.000 und 10.000 synthetische Events vollständig angenommen und replaybar.
- 10.000-Event-Baseline: ca. 163.000 Events/s, p95 ca. 8 µs, Queue 1024, Backpressure 28; kein Eventverlust im Test.
- Live-API-Paket integriert: 29 Quellen im Register; 23 `measured`, 2 `unavailable`, 3 `configured`, 1 `not_configured`; Live-Aktivierung bleibt deaktiviert und Plausibilität `not_run`.
- Produktfamilie integriert: Apophis-Systems als Dachmarke, Aether Core sowie Nyx Intelligence, Aegis Assurance, Atlas Response und Hermes Markets; Dashboard bleibt `not_built`.

## Implementierung

1. Claim-/ReviewCase-Schema: `schemas/apophis-claim-review-v1.schema.json`
2. Plausibility Engine: sechs Stufen, Begründung, Scope, Gegen-Evidenz, Quellenabhängigkeit.
3. Evidence-Gates: Klasse, Status, Zeitstempel, Quelle und Limitierungen fail-closed.
4. CI: `.github/workflows/ci.yml`.
5. Händler-Pilot: synthetische Kaffee-/Olivenöl-Preis-Snapshots.
6. Gegen-Evidenz: `disputed`-Nachweise und abhängige Ableitungen bleiben sichtbar.
7. Governance: Rollen, Trennung der Aufgaben, Security-Owner für Hochrisiko-Scope.
8. Föderation: Policy-denied records, synthetischer Zweck, Exit-Test.
9. Threat Model: fünf Bedrohungsklassen und Nicht-Ziele.
10. Souveränitätsmatrix: Betreiber, Rechtsraum, Residenz, Portabilität, Audit, Exit, Security.
11. **Nordstern:** Geo/Space, Umwelt/Hydrologie, Mobilität/Logistik, KRITIS/Versorgung, Bevölkerung/Gebäude, zivile Signale/Medien, Governance/Recht/Haushalt und Assurance/Review.
12. **Data Intake & Heuristik:** fünf Datenfamilien, Envelope-Vertrag, Duplikat-/Autorisierungs-/Einheiten-Gates und erklärbare Heuristiken.
13. **Adapter-SDK:** lokale Dateien, JSON/NDJSON/CSV/GeoJSON, synthetischer Familienkatalog und HTTPS-read-only als explizit deaktivierte Live-Konfiguration.
14. **Live-API-Register:** `data/live-apis/API-CHECK-2026-12-20.json`, `config/live-source-registry-v1.json`, `src/apophis_platform/live_sources.py` und `docs/LIVE-API-INTEGRATION.md`.
15. **Produktfamilie:** `config/product-family-v1.json`, `src/apophis_platform/product_family.py` und `docs/PRODUCT-FAMILY-ARCHITECTURE.md`.

## Verifizierte Beispielbefunde

- Kaffee-Lagebild: `Plausibel` im synthetischen Scope; drei Beobachtungen aus zwei direkten Quellen plus einer abhängigen Schätzung.
- Olivenöl-Lagebild: widersprüchliche Evidenz bleibt als `Widerlegt im geprüften Scope`/Gegen-Evidenz sichtbar.
- Föderierter Datensatz mit falschem Zweck: policy-denied.
- Hochrisiko-Review ohne Aufgabentrennung/Security-Owner: abgelehnt.
- GEIC-Einheit `kg` für Leistung: fail-closed invalid.
- Nordstern-Konfiguration: `valid`, aber `design-only`; Live-Konnektoren und automatische Aktionen bleiben deaktiviert.

## Grenzen

Die Daten sind synthetisch. Der Build ist keine Rechtsprüfung, keine Zertifizierung, keine reale Marktvalidierung, keine Sensor-/Quellenauthentifizierung und keine Produktionsfreigabe. Sicherheits- und Verteidigungsbezug bleibt auf defensive Assurance, Governance, Simulation und Interoperabilität begrenzt. Es gibt keine Zielauswahl, Waffensteuerung, Einsatzbefehle, verdeckte Sammlung oder automatische Intervention.

Der bereitgestellte Nordstern-Text nennt reale offene Datenquellen und Standards als mögliche Adapter. Sie wurden in diesem Build nur als Metadaten und Designziele katalogisiert; es wurden keine Live-Abfragen, Zugangsdaten, personenbezogenen Profile oder verdeckten Sammelpfade eingerichtet.

Die neue Reihenfolge lautet: Adapter empfangen und normalisieren → Synthetic Conformance → Replay/Fehler-/Betriebsprüfung → erst danach Plausibilitätsstufen für den multimodalen Bestand. Hardware-, RF-, CAN-, Modbus- und Biosignaladapter bleiben bis zu separaten Autorisierungs- und Sicherheitsnachweisen deaktiviert.

Der Go-Lasttest ist eine lokale Funktionsbaseline auf der Sandbox, keine Produktions-SLO-Zusage. Es fehlen noch persistenter Broker, verteiltes Replay, reale Eventgrößen, Netzwerk- und Containerlimits sowie ein unabhängiger Belastungstest.

Der HTTPS-Adapter ist als read-only, allowlist-, Timeout- und Größen-begrenzter Transport implementiert, aber standardmäßig deaktiviert. Lokale Datei- und synthetische Adapter sind aktiv; Hardware- und Maschinenprotokolladapter sind als Envelope-/Gateway-Verträge vorhanden und benötigen reale Betreiber-, Schema-, Kalibrierungs- und Sicherheitsnachweise.
