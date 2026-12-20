# Apophis-Systems — Produktfamilienarchitektur

## Entscheidung

**Apophis-Systems** ist der Familienname. **Aether Core** ist der gemeinsame Vertrauens-, Daten-, Evidenz- und Governance-Kern. Die Domänenprodukte sind:

- **Nyx Intelligence** — strategische Analyse, Quellenvergleich, Mustererkennung und Szenarien.
- **Aegis Assurance** — defensive Sicherheitslagebilder, Kritische-Infrastruktur-Assurance und Resilienz.
- **Atlas Response** — ziviler Katastrophenschutz, Krisenlagebilder, Infrastruktur, Hydrologie, Mobilität und Logistik.
- **Hermes Markets** — Markt-, Handels-, Devisen- und Lieferkettensignale.

`Chronos` bleibt als möglicher interner Aether-Dienst für Zeitreihen, Aktualität und Replay reserviert; es ist in diesem Build keine zusätzliche Marktproduktlinie.

## Aether Core

Aether bündelt die gemeinsamen technischen und organisatorischen Funktionen:

- Identity und Zugriffskontrolle
- Data Intake und Evidence Envelopes
- Ontologie `Source → Evidence → ReviewCase`
- Provenienz, Digest und Audit
- Adapter-Conformance und Synthetic-First-Tests
- Replay und Simulation
- Plausibilitätsstufen ohne Prozentwahrscheinlichkeiten
- Governance, Policy und menschliche Review
- kontrollierte Föderation und Datenräume

Die Produktlinien sind Profile auf diesem Kern, keine voneinander losgelösten Datenkopien. Datenzugriff bleibt zweck-, rollen-, klassifikations- und adaptergebunden.

## Sicherheits- und Betriebsgrenzen

Alle Produktlinien haben in Build 0.2 `external_actions: disabled`. Live-Konnektoren sind nicht durch die Namensgebung aktiviert. Der aktuelle Stand bleibt:

1. Daten empfangen und normalisieren.
2. Adapter synthetisch konform testen.
3. Replay, Fehler- und Lastverhalten prüfen.
4. Erst danach domänenspezifische Plausibilitätsregeln anwenden.
5. Live-Quellen nur mit Rechteprüfung, Allowlist, Timeout, Größenlimit, Klassifikation, Aufbewahrung, Security-Review und menschlicher Freigabe integrieren.

Es gibt kein Dashboard in diesem Build. Der Produktfamilienstatus ist `dashboard_status: not_built`.

## Profilgrenzen

| Produkt | Erlaubter Schwerpunkt | Nicht vorgesehen |
|---|---|---|
| Nyx | Evidenzgebundene strategische Analyse | verdeckte Beschaffung, unzulässige Personenprofilbildung, automatische Maßnahmen |
| Aegis | Defensive Assurance und Resilienz | Zielauswahl, Waffensteuerung, offensive Schadensoptimierung, Einsatzbefehle |
| Atlas | Zivile Krise, Infrastruktur und Logistik | automatisierte Evakuierung, Personenpriorisierung, automatische Eingriffe |
| Hermes | Märkte, Handel und ökonomische Signale | nicht autorisierte Handelsausführung, Marktmanipulation, Finanzprofilbildung |

Die Einordnung ist ein Governance- und Architekturprofil, keine Behauptung von Rechtskonformität, Zertifizierung, Produktionsreife oder EU-Souveränität.
