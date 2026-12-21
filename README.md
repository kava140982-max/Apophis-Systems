# Apophis-Systems — Build 0.2

**Apophis-Systems** ist die Dachfamilie. Der gemeinsame **Aether Core** verbindet Datenaufnahme, Evidenz, Provenienz, Ontologie, Adapter-Conformance, Replay, Plausibilitätsstufen, Governance und Audit. Darauf bauen vier getrennte Produktlinien auf: **Nyx Intelligence**, **Aegis Assurance**, **Atlas Response** und **Hermes Markets**.

Der lokale MVP führt weiterhin die vier bereitgestellten Apophis-Artefakte als technische Profile und Integrationsgrenzen zusammen: CivilianSafetyPlattform (CSP), Command Center (ACSC), Green_Eye/GEIC sowie Apophis AI Toolbox v0.3.0 einschließlich Assurance Workbench und M54.

[Deutsch] · [English](README.en.md) · [Français](README.fr.md)

**Dies ist ein tatsächlich ausführbarer lokaler Integrationsbuild, aber noch keine verteilte europäische Cloud-/Edge-Plattform.** Der erste Build demonstriert ein Evidence Lab: Ein synthetischer CSP-Report und ein synthetischer Green_Eye-Datensatz werden vom ACSC-Adapter und dem GEIC-Invariant-Core geprüft und gemeinsam in dieselbe lokale ACSC-Ledgerinstanz importiert. Beide bleiben daher als `simulation` klassifiziert. Mit realem, entsprechend markiertem Sensorinput nutzt der Adapter `local_sensor`, weiterhin `unverified`. Eine synthetische Assurance-Case-Datei wird mit der Toolbox Workbench separat bewertet.

## Schnellstart (im Manus-Arbeitsbereich)

```bash
cd /home/ubuntu/work/apophis-systems
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
node --version  # Node.js >=18 für den GEIC-Core
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m src.apophis_platform.cli status
.venv/bin/python -m src.apophis_platform.cli profiles
.venv/bin/python -m src.apophis_platform.cli demo --output build/demo
.venv/bin/python scripts/security_gate.py
go test ./...
```

`APOPHIS_WORKSPACE` kann auf den Ordner zeigen, der `repos/`, `toolbox-v030/` und `zip/` enthält. Ohne diese Variable wird der übergeordnete Arbeitsordner verwendet. Der Demolauf verwendet ausschließlich synthetische Beispieldaten, schreibt in einen neuen bzw. leeren Output-Ordner und öffnet keine Netzwerkverbindungen.

## Was im Build implementiert ist

- Maschinenlesbares Profilformat mit fünf konfigurierbaren Produktprofilen und expliziter Aktivierungssemantik.
- Maschinenlesbares Produktfamilienregister für Apophis-Systems, Aether Core, Nyx, Aegis, Atlas und Hermes; alle Produktlinien bleiben synthetisch-first und ohne externe Aktionen.
- Kopie des kompletten 54-Modul-Katalogs als Metadaten/Capability Registry; sie startet die Module nicht.
- Validierung der Toolbox-Katalogintegrität (54 Einträge, eindeutige IDs, deklarierte Module als isolierte Komponenten).
- Lokaler CSP-Report- und Green_Eye-Evidence-Adapterlauf in derselben ACSC-Instanz; das synthetische Green_Eye-Fixture wird zusätzlich vom echten GEIC-Invariant-Core erneut geprüft. Ledger- und Auditketten werden verifiziert.
- Export einer kleinen Ontologie-Projektion `Source → Evidence → ReviewCase` mit Quelltyp, Provenienz, Status und Scope; Ontologie ist ein neues Apophis-Plattformkonzept, nicht ein Palantir-Produktbestandteil.
- Integrierte Nutzung der Assurance Workbench als separater lokaler Case-Evaluator. Nur Fall-/Ergebnisdaten werden ausgewertet; keine Toolbox-Module werden automatisch aufgerufen.
- Fail-closed Tests für Profil-/Katalogregeln und die Trennung von Simulation und Sensorquelle.
- Lokale Vertrauenskette in `src/apophis_platform/assurance_hardening.py`: Ed25519-Evidenzsignaturen mit Key-ID/Rotation/Widerruf, vollständige Digest-Neuberechnung, Nonce-/Sequenz-Replay-Schutz, bounded JSON-/Pfadgrenzen, einmalige payload-gebundene Freigaben und manipulationsdetektierende Audit-Hashkette.
- Bounded Go-Queue: Überlastung wird als sichtbares Backpressure-/Rejected-Signal behandelt und blockiert nicht unbeschränkt.

## Argus Recon / ACE — automatisierte Datenverarbeitung

Der lokale Integrationsblock `integrations/argus-recon/` verarbeitet synthetische oder ausdrücklich autorisierte Records. Er prüft Schema, Einheit, Zeit, Scope und Digest und erzeugt robuste, erklärbare Ausreißersignale. Ein Signal führt zu `pending_human_review` und hat `operational_effect: none`.

Eine Anomalie ist hier eine Abweichung von einer definierten Vergleichsbasis. Sie bestimmt keine Ursache und löst keine operative Aktion aus. Live-Quellen, Scans, Payload-Ausführung und Outbound bleiben deaktiviert.

> KI kann Ergebnisse erzeugen, deren einzelne Bestandteile formal verifizierbar sind. Daraus entsteht keine universelle Unfehlbarkeit des Gesamtsystems.

Auf Apophis bezogen bedeutet das: Ein Hash kann die gespeicherte Fassung einer Quelle prüfen. Ein Schema kann Pflichtfelder erzwingen. Ein Replay-Test kann Reproduzierbarkeit zeigen. Eine Anomalieprüfung kann eine Abweichung nach einer festgelegten Methode markieren. Kein einzelner Nachweis beweist, dass die Quelle wahr, der Kontext vollständig oder die Gesamtschlussfolgerung richtig ist. Deshalb bleiben Gegen-Evidenz, Aktualität, Scope, Lineage, Quarantäne und menschliche Review sichtbar.

## Bedienmodell und Aktionsgrenze

Profile bestimmen, welche Adapter und lokalen Funktionen verfügbar sind. Jede Aktion in dieser Ausbaustufe ist ein lokaler Import, eine Prüfung oder ein Evidence-Export. Freigabe-/Entscheidungsobjekte bleiben Vorschläge bzw. Review-Einträge (`operational_effect: none`). Es gibt keine Modell-Agenten, keine Live-Prognose, keine Warnweiterleitung, keine Hardware-/Hostoperation, keine Produktionskonnektoren und keine automatisierte externe Side-Effect-Route.

Alle Toolbox-Fähigkeiten sind einzeln im Katalog sichtbar, aber standardmäßig `catalog-only`. Eine spätere Ausführung braucht pro Modul einen expliziten Adapter mit Input-/Output-Schema, Rechteumfang, erlaubten Dateipfaden, Netzwerk- und Subprozessrichtlinie, Ressourcen-/Timeoutgrenzen, Fehlersemantik und Tests. M50 bleibt Szenario-Evaluator, M51/M52 Policybibliotheken, M54 Klassifizierungs-/Gap-Hilfe.

## Verzeichnisstruktur

```text
config/profiles.json            Produktprofile, Auswahl und Aktivierungsstufen
config/product-family-v1.json   Dachmarke, Aether Core und vier Produktlinien
config/ontology-model.json      Apophis-Objekt-/Beziehungsentwurf
registry/toolbox-modules.json   Kopie des vollständigen v0.3.0-Modulkatalogs
src/apophis_platform/           Profil-, Katalog- und Lab-Orchestrierung
schemas/                         plattforminterne Evidence-Hülle
build/                            reproduzierbare lokale Demoberichte (generiert)
```

## Abgrenzung zu Referenzsystemen und EU-Zielen

Palantir Foundry Ontology, Actions, AIP und Apollo werden in der Architekturarbeit als fachliche Referenzmuster verwendet: semantische Objekte/Links, explizit kontrollierte Änderungen, KI-Workflows mit Evaluation/Governance sowie Release-/Deploymentsteuerung in heterogenen Umgebungen. Dieser Build stellt keine Funktionsgleichheit oder Produktbeziehung zu Palantir dar.

Der Europabezug wird als prüfbare Zielanforderung an austauschbare Anbieter, offene Verträge, kontrollierte Datenfreigabe, Semantik, Portabilität und Edge-/On-prem-/disconnected Profile operationalisiert. Das Build behauptet weder EU-Souveränität noch Rechtskonformität, Zertifizierung, EUCS-Konformität oder Datenraummitgliedschaft. Dafür fehlen verifizierbare Betriebs-, Eigentums-, Rechts-, Sicherheits- und Auditnachweise.

## Nutzungsrechte

Für Apophis-eigene Bestandteile gilt die [Projektlizenz](LICENSE-APOPHIS-SYSTEMS-KAI-VALENTA.md): Ansehen ist erlaubt; notwendige interne Kopien und Änderungen sind für nicht-kommerzielle Entwicklungsarbeit am Apophis-Projekt ausdrücklich gestattet. Weitergabe von Kopien, reproduzierende Veröffentlichung und kommerzielle Nutzung benötigen vorherige schriftliche Genehmigung. Veröffentlichungen zum Projekt müssen „Apophis-Systems | Kai Valenta“ nennen. Drittsoftware, Abhängigkeiten und eigenständige Drittmarken unterliegen ihren eigenen Rechten und Lizenzbedingungen.

## Verifikation und Grenzen

Die lokale Plattformtestsuite deckt den Buildcode ab. Vorhandene upstream-Tests sind separat dokumentiert in `../delivery/BUILD-STATUS.md`: GEIC- und Adaptertests bestanden; ACSC-Gesamtsuite hat einen bereits im unveränderten Baseline-Commit reproduzierten Showcase-Fehler. Toolbox-Berichte dokumentieren isolierte Modultests und Workbenchtests, keinen monolithischen Plattformlauf. Das Build ist keine unabhängige Sicherheitsprüfung, wissenschaftliche Validierung, Sensor-Kalibrierung, externe Prüfung oder Produktionsfreigabe.

Die Hardening-Suite ist ein lokaler synthetischer Nachweis der implementierten Softwarepfade. Schlüsselmaterial bleibt im Prozess und muss für einen realen Betrieb durch einen geprüften KMS/HSM-/Lifecycle-Prozess ersetzt werden. Kubernetes-/Container-Images sind teilweise noch ein Release-Gate, wenn kein verifizierter OCI-Digest vorliegt; reale Hardware-, Sensor-, HIL-, SafeStop-, Netzwerk- und unabhängige Kryptografieprüfungen sind nicht Bestandteil dieses Repositories.
