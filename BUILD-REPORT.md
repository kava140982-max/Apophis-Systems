# Plattform-Buildbericht 0.1.0

**Stand:** 20.12.2026 · lokaler Entwicklungsbuild, nicht veröffentlicht.

## Eingebundene Quellstände

- ACSC: Commit `5ed52d1` plus lokale, nicht gepushte Report- und Green_Eye-Adapteränderungen im Arbeitsbaum.
- GEIC: bereitgestellter Prototyp unter `../zip/`; dessen JavaScript-Invariant-Core wird im Demo über `scripts/geic-validate.mjs` ausgeführt.
- Apophis AI Toolbox v0.3.0: Extrakt unter `../toolbox-v030/`; der maschinenlesbare 54-Modul-Katalog ist als `registry/toolbox-modules.json` kopiert. Workbench-Beispiel und -Evaluator werden lokal über die Python-CLI ausgeführt.
- CSP: Der bestehende CLI-Reportadapter wird in ACSC verwendet. Der Plattformdemo-Report ist ein synthetisches Fixture und startet den CSP-Simulationslauf nicht selbst.

## Verifikation

Laufumgebung: Python 3.12.3 in `/tmp/apophis-cc-venv` mit `cryptography 51.0.1`; Node.js 22.x. Die genaue lokale venv ist temporär; sie ist nicht in der Lieferung enthalten.

Aus `european-platform/` ausgeführt:

```bash
/tmp/apophis-cc-venv/bin/python -m unittest discover -s tests -v
/tmp/apophis-cc-venv/bin/python -m src.apophis_platform.cli status
/tmp/apophis-cc-venv/bin/python -m src.apophis_platform.cli demo --output build/demo
```

- Plattformtests: 5 bestanden, 0 fehlgeschlagen; einschließlich Negativtest, der eine inkompatible GEIC-Einheit fail-closed als ungültig ablehnt.
- Registry: 54 eindeutige Katalog-IDs, 53 Python-Pakete und 1 Go-Paket.
- Profile: 5 geladen; externe Aktionen in allen Profilen deaktiviert.
- Evidence-Lab: 1 synthetischer CSP-Report und 1 synthetischer Green_Eye-Eintrag in derselben ACSC-Instanz importiert.
- GEIC: synthetisches Green_Eye-Batch mit einer Beobachtung durch `inspectEvidenceBatch` als `valid` geprüft.
- ACSC: 2 Ledgerereignisse plus 1 Review-Auditereignis; Ledgerprüfung 2/2 und Auditprüfung 3/3 gültig.
- Review: Status `pending_human_review`, `operational_effect=none`.
- Assurance Workbench: synthetischer Research-Case; Ergebnis `STRUCTURALLY_SUPPORTED_WITHIN_DECLARED_SCOPE`.
- Die Workbench-Ausführung reproduziert nicht die in der Case-Datei deklarierte Ausführung.

## Buildartefakte

`build/demo/` enthält CSP- und Green_Eye-Fixtures, GEIC-Prüfbericht, Ontologieprojektion, Toolbox-Workbench-Report und Plattformreport. Alle Dateien sind lokale Demodaten.

## Grenzen

Die Plattform startet weder CSP noch Sensorhardware. Der GEIC-Core validiert nur das synthetische Fixture. Das Demo besitzt keine Netzwerkverbindung, Modellruntime, föderierte Konnektoren, Nutzeridentität, verteilte Speicherung, Edge-Deploymentsteuerung oder externe Aktionsausführung. Der Katalog aktiviert keine Toolbox-Module. Hashketten und SHA-256 authentifizieren keine Quelle und schützen nicht vor einem privilegierten Akteur, der die Ablage vollständig ersetzt.

Vorhandene Tests aus den Quellprojekten bleiben getrennte Befunde und sind im übergeordneten `../delivery/BUILD-STATUS.md` dokumentiert. Die ACSC-Gesamtsuite hat einen auf dem unveränderten Basiscommit reproduzierten Showcase-Testfehler. Die Plattformtests machen diesen Fehler nicht zu einem bestandenen Test.

## Nutzungsrechte

Für Apophis-eigene Bestandteile gilt `LICENSE-APOPHIS-SYSTEMS-KAI-VALENTA.md`: Projektentwicklung einschließlich notwendiger interner Kopien und Änderungen ist ausdrücklich für nicht-kommerzielle Zwecke gestattet. Weitergabe von Kopien, reproduzierende Veröffentlichung und kommerzielle Nutzung erfordern vorherige schriftliche Genehmigung. Veröffentlichungen müssen „Apophis-Systems | Kai Valenta“ nennen. Drittsoftware, Abhängigkeiten, unabhängige Marken und Beiträge Dritter sind separat zu prüfen und fallen nicht automatisch unter diese Projektlizenz.
