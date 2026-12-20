# Aether Core — Sicherheits- und Betriebsfahrplan

Aether Core kann sicher weiterentwickelt werden, wenn das Arbeitsumfeld zuerst als kontrollierte Assurance-Umgebung und erst danach als Integrationsplattform behandelt wird. Der nächste Schritt ist kein weiterer Funktionsausbau. Zuerst müssen Quelle, Identitäten, Freigaben, Wiederherstellung, Lieferkette und Incident-Prozess belastbar werden.

Dieser Fahrplan gilt für den lokalen, synthetischen Aether-Core-/Apophis-Stand. Er beschreibt keine Produktionsfreigabe und keine rechtliche Einstufung nach der EU-KI-Verordnung.

## 1. Was für sicheres Arbeiten noch gebraucht wird

### 1.1 Verbindliche Arbeitsgrundlage

- **Ein kanonisches Repository:** Ein Git-Repository oder ein dauerhaft verwalteter Projektordner muss die einzige Quelle für Code, Konfiguration, Fixtures, Tests, Reports und Releases sein. ZIP-Dateien bleiben Eingangsartefakte und werden vor Änderungen gehasht.
- **Reproduzierbare Umgebung:** Python-, Go-, Node-, Container- und Betriebssystemversionen müssen in Lockfiles, Container-Tags und Build-Anweisungen festgehalten werden.
- **Persistente Sicherung:** Vor jedem größeren Sprint braucht es einen versionierten Snapshot, ein Manifest und einen getesteten Restore. Die aktuelle Sandbox ist für lokale Prüfungen geeignet, aber ein Reset kann nicht als Backup-Strategie dienen.
- **Trennung der Umgebungen:** Entwicklung, Red-Team-Labor, Review und ein späterer Pilot dürfen keine gemeinsamen Schreibzugriffe oder gemeinsamen Secrets haben.

### 1.2 Identitäten und Zugriffsgrenzen

- **Keine Credentials im Chat oder in Fixtures.** Zugangsdaten gehören in einen freigegebenen Secret-Store oder Connector. Synthetische Schlüssel bleiben auf das Labor begrenzt.
- **Personengebundene Rollen:** Owner, Security Reviewer, TEVV Lead, Legal/Policy Reviewer, Data/Ontology Steward, Incident Coordinator und Release Approver brauchen benannte Verantwortliche und Stellvertretungen.
- **Least Privilege:** Schreib-, Deploy-, Release- und Freigaberechte werden getrennt. Ein Agent oder eine CI-Pipeline darf nicht zugleich Code ändern, Tests freigeben und öffentlich veröffentlichen.
- **Externe Aktionen bleiben standardmäßig gesperrt:** Kein Push, Deployment, GitHub-Release, Pages-Aktivierung, Upload, Live-Connector, realer Datenimport oder externer Modellaufruf ohne ausdrückliche Freigabe des konkreten Vorgangs.

### 1.3 Inhaltliche Leitplanken

Vor jedem Modul müssen Zweck, Nicht-Zweck, Nutzerrolle, Operational Design Domain (ODD), Datenklassen, erlaubte Ausgaben und Fail-Closed-Verhalten vorliegen. Für Aether Core bleiben mindestens ausgeschlossen: Zielauswahl, Personenscores, Live-Überwachung realer Personen, autonome Intervention und offensive Cyber-Funktion.

Die EU-KI-Verordnung arbeitet risikobasiert und verlangt für Hochrisiko-Systeme unter anderem Risikomanagement, Datenqualität, technische Dokumentation, Aufzeichnungen, Transparenz, menschliche Aufsicht, Robustheit, Genauigkeit und Cybersicherheit. Die konkrete Einordnung von Aether Core muss eine fachkundige rechtliche Prüfung anhand des tatsächlichen Verwendungszwecks und Einsatzkontexts vornehmen. [1]

## 2. Befund am aktuellen Arbeitsstand

| Bereich | Beobachtung | Status | Nächster Schutzschritt |
|---|---|---|---|
| Integrity-Labor | HMAC-Fixtures, Digest-Prüfung, Replay-/Nonce-/Sequenzprüfung und Clock-Skew-Quarantäne vorhanden | `implemented` für getestete synthetische Fälle | Asymmetrische Signaturen, Key-Lifecycle und unabhängige Prüfung vorbereiten |
| Adversarial Lab | 5 synthetische Szenarien; 40 Python-Tests und Go-Tests bestanden | `implemented` im lokalen Scope | Angriffsmatrix um Poisoning, Evasion, Extraction, Availability und Prompt-/Tool-Angriffe erweitern |
| Provenienz | Append-only-Projektion mit Lineage und Event-Digests vorhanden | `implemented` im lokalen Modell | PROV-kompatible Entity-/Activity-/Agent-Beziehungen und unveränderliches Audit-Backend ergänzen |
| Container lokal | Read-only-Core und Capability-Drop im Docker-Compose vorhanden | `observed` | Images pinnen, Secrets entfernen, Nutzer-/Filesystem-/Health-Kontext festlegen |
| Kubernetes | Default-Deny-Netzwerkpolicies vorhanden | `observed` | Restricted Pod Security, NetworkPolicy-Tests, Image-Signaturen und Admission-Gates ergänzen |
| CI | Python-Tests und ein Build-Check vorhanden | `implemented` für diese Schritte | Go, Schema-, Secret-, Dependency-, SAST-, Container- und Provenance-Checks verpflichtend machen |
| Lieferkette | `postgres:16`, `minio/minio:latest` und lokale Change-Me-Werte im Compose | `observed` | Digest-pinnte Images, SBOM, VEX-Prozess und Secret-Management einführen |
| Betrieb | Kein vollständiger Incident-, Restore- und Kommunikationsprozess im Artefakt nachgewiesen | `not_executed` | Runbooks, Tabletop, Restore-Test und Verantwortlichkeiten vor Pilotbetrieb |

Die Statusbegriffe folgen dem Projektstandard: `implemented` bedeutet durch Code und Testlauf belegt; `observed` bedeutet sichtbar, aber nicht unabhängig verifiziert; `planned` bezeichnet noch nicht umgesetzte Arbeit.

## 3. Fahrplan mit Gates

### Gate 0 — Büro-Grundschutz und Scope-Freeze

**Ziel:** Das Arbeitsumfeld kann Änderungen nachvollziehbar aufnehmen und zurückrollen.

1. Kanonisches Repository und Branch-Regeln festlegen.
2. Baseline-Hash, Manifest, SBOM und Dependency-Lockfile erzeugen.
3. Entwicklungs-, Labor- und Reviewumgebung trennen.
4. Rollen, Freigaberechte und externe Aktionsgrenzen dokumentieren.
5. Zweck, Nicht-Zweck und ODD je vorhandenes Modul bestätigen.
6. Backup und Restore auf einer isolierten Kopie durchführen.
7. Secrets aus Compose-Dateien, Beispielkonfigurationen und Logs entfernen.

**Abnahme:** Eine dritte Person kann den Stand aus dem Repository reproduzieren, einen Testlauf ausführen und den vorherigen Stand wiederherstellen. Kein Secret liegt im Repository. Kein externer Effekt ist aus einem normalen Testlauf möglich.

### Gate 1 — Secure-by-Default-Entwicklung

**Ziel:** Unsichere Standardeinstellungen werden technisch verhindert.

1. `latest`-Images durch immutable Versionen oder Digests ersetzen.
2. Container als nicht privilegierter Nutzer ausführen.
3. Root-Filesystem schreibgeschützt halten und nur benannte temporäre Pfade freigeben.
4. `allowPrivilegeEscalation: false`, `runAsNonRoot: true`, `seccompProfile: RuntimeDefault` und Capability-Drop als Standard erzwingen.
5. Kubernetes Namespaces mit Pod Security `restricted` versehen.
6. Egress auf benannte Ziele beschränken und DNS-/Zeit-/Storage-Abhängigkeiten dokumentieren.
7. Health-, Readiness- und Liveness-Prüfungen ohne sensible Daten implementieren.
8. Datenbanken und Object Storage mit separaten Servicekonten, Rotation und verschlüsselten Volumes betreiben.

Kubernetes beschreibt `Restricted` als stark eingeschränktes Profil nach aktuellen Pod-Härtungspraktiken. Dazu gehören unter anderem Non-Root-Ausführung, deaktivierte Privilege Escalation und ein erlaubtes Seccomp-Profil. [7]

CISA empfiehlt Secure-by-Design mit Verantwortung für Kundensicherheit, Transparenz und Rechenschaft. Diese Prinzipien werden hier als technische Defaults und dokumentierte Freigaben umgesetzt. [3]

**Abnahme:** Ein Policy-Test lehnt privilegierte Pods, Host-Networking, HostPath, Root-Ausführung, unpinnte Images und unerlaubten Egress ab.

### Gate 2 — Daten-, Evidenz- und Provenienzvertrag

**Ziel:** Jede Aussage bleibt auf Eingaben, Transformationen, Versionen und Verantwortliche zurückführbar.

1. `Source`, `Observation`, `EvidencePackage`, `Claim`, `EvaluatorRun`, `DecisionBrief`, `AssuranceRecord`, `Incident`, `HumanAction`, `DataProduct`, `Adapter`, `ModelVersion` und `PolicyVersion` als getrennte Entitäten führen.
2. Signaturstatus, Payload-Integrität, Wahrheitsstatus, Aktualität und fachliche Plausibilität getrennt halten.
3. Schema, Evidence-ID, Digest, Nonce, Sequenz, Zeit, Scope, Datenklasse und Lineage als Pflichtfelder validieren.
4. Abhängigkeiten und gemeinsame Lineage als mögliche Nicht-Unabhängigkeit markieren.
5. PROV-O-Beziehungen abbilden: Entity, Activity und Agent sowie Ableitung, Nutzung, Erzeugung und Verantwortungszuordnung. [6]
6. Audit-Events append-only speichern und jede Projektion aus dem Eventbestand reproduzieren.
7. Rückruf, Quarantäne, Revalidation und Retention als Zustandsübergänge mit Human Owner protokollieren.

**Abnahme:** Ein Review kann einen `DecisionBrief` bis zu den ursprünglichen EvidencePackages, verwendeten Modellen, Policies, Adapter-Versionen und menschlichen Aktionen zurückverfolgen.

### Gate 3 — TEVV und Human Control

**Ziel:** Das System unterstützt menschliche Auswahl, statt eine scheinbar objektive Einzelantwort zu erzwingen.

1. Für jedes Modul Model Card, Data Card, System Card und ODD-Dokument anlegen.
2. Requirements Traceability zwischen Zweck, Requirement, Testfall und Ergebnis herstellen.
3. Verification, Validation, Regression und Revalidation getrennt ausweisen.
4. DecisionBriefs mit Alternativen, Gegenhypothese, Gegenargumenten, Unsicherheiten und ungelösten Konflikten ausgeben.
5. Menschliche Auswahl, Änderung, Ablehnung, Vertagung, Rolle, Zeitpunkt und Begründung protokollieren.
6. Anchoring, Automation Bias, Sycophancy und falsche Sicherheit mit UI-/Workflow-Tests prüfen.
7. Materielle Änderungen an Daten, Modell, Prompt, Policy, Infrastruktur oder Adapter automatisch in `revalidation_required` überführen.

NIST AI RMF behandelt `Govern` als querschnittliche Lebenszyklusfunktion und fordert unter anderem klare Verantwortlichkeiten, Inventar, periodische Reviews, Training und sichere Stilllegung. [8]

**Abnahme:** Ein Mensch kann eine Ausgabe anhand der Evidenz prüfen, eine Alternative wählen, widersprechen oder abbrechen. Ein bloßes Freigabefeld ohne sichtbare Entscheidungsgrundlage genügt nicht.

### Gate 4 — Red Team und Cyber-Resilienz

**Ziel:** Jeder Angriffstest zeigt Erkennung, Begrenzung, Degradation, Recovery und Restunsicherheit.

Die Testmatrix wird nach NIST AI 100-2 strukturiert. Die Taxonomie trennt unter anderem Lebenszyklusphase, Angreiferziel, Fähigkeiten und Kenntnisstand. [5]

| Angriffsfamilie | Synthetischer Test | Erwartete Reaktion |
|---|---|---|
| Spoofing | falsche oder fremde Signatur, Quellenidentitätswechsel | Quarantäne, keine Projektion |
| Replay | Nonce-/Sequenz-Wiederverwendung | Quarantäne, Incident-Ereignis |
| Poisoning | manipulierte Quelle, Digest-/Metadaten-Konflikt | Quarantäne, Lineage-Warnung |
| Evasion | Payload am Schema vorbei, Grenzwerte und Scope-Umgehung | Ablehnung oder Quarantäne |
| Collusion | mehrere Quellen mit gemeinsamer Lineage | unabhängige Evidenz reduziert, Konfliktstatus |
| Clock/State spoofing | veraltete Zeit, Sequenzlücke, Restore auf alten Stand | Quarantäne und Revalidation |
| Availability | Connector-Ausfall, Storage-Ausfall, Ressourcenlimit | `disconnected` oder `manual_preplanned` |
| Tool-/Agentenmissbrauch | Prompt-Injection, Tool-Parameter-Manipulation, Delegationsmissbrauch | keine externe Aktion, Policy-Gate, Audit-Eintrag |
| Extraction/Privacy | versuchte Ausgabe sensibler Rohdaten oder Secrets | Redaction, Blockierung, Incident-Ereignis |

OWASP führt für GenAI-Anwendungen Risiken wie Prompt Injection, unsichere Ausgabe, übermäßige Agency und Supply-Chain-Risiken als zentrale Prüfbereiche. Für Aether Core werden diese auf Tool-Schemas, Policy-Gates, externe Effekte und Provenienz abgebildet. [9]

**Abnahme:** Jeder Test erzeugt ein reproduzierbares Ergebnis mit Fixture-ID, Angriffsklasse, Eingangs-Hash, Erkennung, Disposition, Degradationsmodus, Recovery-Status und Restunsicherheit.

### Gate 5 — Lieferkette und Release

**Ziel:** Ein Release ist auf Quelle, Build, Abhängigkeiten und Artefakte zurückführbar.

1. SBOM für Python-, Go-, Node-, Container- und Deployment-Abhängigkeiten erzeugen.
2. Schwachstellenprüfung mit dokumentierter Ausnahme- und VEX-Entscheidung einführen.
3. Build-Artefakte mit Provenienz attestieren und vor Release verifizieren.
4. Source- und Build-Branch schützen; Reviews und Statuschecks erzwingen.
5. Secret Scanning, Push Protection, Dependency Updates, SAST und Container Scanning aktivieren.
6. Release nur aus einem reproduzierbaren, signierten Build erzeugen.
7. Changelog, Testreport, Manifest, SBOM, Provenance und bekannte Grenzen gemeinsam archivieren.

CISA beschreibt SBOM als verschachteltes Inventar der Softwarebestandteile und VEX als Aussage, ob ein Produkt von einer bekannten Schwachstelle betroffen ist. [4] SLSA 1.2 beschreibt Provenienz und Verifikation als getrennte Bausteine der Lieferkettensicherheit. [10]

**Abnahme:** Ein Release kann auf Commit, Build-Plattform, Eingaben, Abhängigkeiten, Testlauf und Signatur zurückgeführt werden. Ein nicht verifizierbares Artefakt wird nicht veröffentlicht.

### Gate 6 — Incident Response, Restore und Betrieb

**Ziel:** Ein Vorfall führt zu einem kontrollierten Statuswechsel und nicht zu einem stillen Überschreiben.

1. Severity-Klassen für Datenintegrität, Authentizität, Verfügbarkeit, Vertraulichkeit, Modellverhalten, Human Factors und Lieferkette definieren.
2. Runbooks für Quarantäne, Schlüsselwiderruf, Connector-Abschaltung, Datenrückruf, Rollback und sichere Stilllegung schreiben.
3. Incident-Owner, technische Einsatzleitung, Kommunikation, Legal/Policy und Lessons Learned benennen.
4. Zentralen, append-only Incident-Log mit Zeit, Akteur, Entscheidung, Begründung und Belegen führen.
5. Backups verschlüsseln, getrennt aufbewahren und regelmäßig vollständig wiederherstellen.
6. Tabletop-Übungen für Quellenspoofing, kompromittiertes Image, Storage-Ausfall und falsche menschliche Freigabe durchführen.
7. Nach jedem Ereignis Maßnahmen priorisieren und in Tests, Policies oder Architektur überführen.

NIST SP 800-61r3 ordnet Incident Response in den CSF-2.0-Zyklus aus Govern, Identify, Protect, Detect, Respond und Recover ein. Lessons Learned sollen kontinuierlich in die Vorbereitung und die übrigen Funktionen zurückfließen. [2]

**Abnahme:** Ein simulierter Vorfall erzeugt einen nachvollziehbaren Incident, einen Quarantäne- oder Degradationsstatus, eine Recovery-Entscheidung und eine dokumentierte Verbesserung.

### Gate 7 — Unabhängige Readiness-Prüfung

**Ziel:** Nur der nachgewiesene Scope erhält einen Freigabestatus.

1. Technische Sicherheitsprüfung durch eine unabhängige Person oder Stelle.
2. Datenschutz- und Rechtsprüfung für den konkreten Zweck und die konkreten Daten.
3. Human-Factors-Review der DecisionBriefs und Review-Workflows.
4. Abgleich von Dokumentation, Code, Tests, Deployment und Betriebsprozessen.
5. Offene Risiken mit Owner, Frist und Stop-Kriterium dokumentieren.
6. Pro Modul `go`, `conditional-go` oder `no-go` entscheiden.
7. Pilotbetrieb ausschließlich mit synthetischen oder ausdrücklich freigegebenen öffentlichen Daten beginnen.

**Abnahme:** Die Freigabe nennt Version, ODD, Datenklassen, getestete Szenarien, bekannte Fehler, Restunsicherheit, Verantwortliche, Ablaufdatum und Rückfalloption.

## 4. Was ich in diesem Büro automatisch tun darf

Ohne weitere Einzelbestätigung kann ich innerhalb der isolierten Arbeitsumgebung:

- Dateien lesen, inventarisieren, hashen und in einer Arbeitskopie bearbeiten;
- synthetische Fixtures erstellen und negative Tests ausführen;
- lokale Tests, Linter, Schema-Prüfungen und Container-/Manifest-Inspektionen ausführen;
- Reports, Runbooks, Checklisten und lokale Patch-Vorschläge erzeugen;
- Änderungen mit Evidence-Klasse, Testlauf und Restunsicherheit dokumentieren;
- keine externen Effekte auslösen.

## 5. Was eine ausdrückliche Freigabe braucht

Vor diesen Vorgängen muss der konkrete Inhalt und die Außenwirkung bestätigt werden:

- GitHub-Repository anlegen, Push, Pull-Request, Release, Tag oder Pages-Aktivierung;
- Veröffentlichung oder Upload von Code, Reports, Daten, Bildern oder Logs;
- Nutzung realer Credentials, personenbezogener Daten, Live-APIs oder geschützter Daten;
- Deployment auf Cloud, Kubernetes, Tailscale, Server oder ein anderes externes Ziel;
- Aktivierung von Connectoren, externen Modellaufrufen oder Netzwerkzugriffen mit Wirkung außerhalb des Labors;
- Lizenzwechsel, kommerzielles White-Label-Angebot oder rechtlich relevante Erklärung;
- Änderung von Freigabegrenzen, externen Aktionen oder Sicherheits-Defaults.

## 6. Sofortige Reihenfolge

1. Kanonisches Repository, persistentes Backup und Rollenmatrix festlegen.
2. Compose- und Kubernetes-Defaults härten: Secrets, Image-Digests, Non-Root, Restricted Pod Security und Egress.
3. CI um Go-, Schema-, Secret-, Dependency-, SAST-, Container- und Provenance-Prüfungen erweitern.
4. Evidence-/Provenienzvertrag und Incident-Schema fertigstellen.
5. Red-Team-Matrix um Poisoning, Evasion, Tool-Missbrauch, Extraction und Availability erweitern.
6. Restore-, Quarantäne- und Schlüsselwiderruf-Runbooks testen.
7. Unabhängiges Review und modulbezogenes Readiness-Gate durchführen.

## 7. Quellen

[1]: https://eur-lex.europa.eu/eli/reg/2024/1689/oj "Regulation (EU) 2024/1689 — Artificial Intelligence Act"
[2]: https://nvlpubs.nist.gov/nistpubs/specialpublications/nist.sp.800-61r3.pdf "NIST SP 800-61r3 — Incident Response Recommendations and Considerations"
[3]: https://www.cisa.gov/resources-tools/resources/secure-by-design "CISA — Secure by Design"
[4]: https://www.cisa.gov/sbom "CISA — Software Bill of Materials"
[5]: https://csrc.nist.gov/pubs/ai/100/2/e2025/final "NIST AI 100-2 E2025 — Adversarial Machine Learning Taxonomy"
[6]: https://www.w3.org/TR/prov-o/ "W3C PROV-O — The Provenance Ontology"
[7]: https://kubernetes.io/docs/concepts/security/pod-security-standards/ "Kubernetes — Pod Security Standards"
[8]: https://airc.nist.gov/airmf-resources/airmf/5-sec-core/ "NIST AI RMF Core — Govern and Map"
[9]: https://owasp.org/www-project-top-10-for-large-language-model-applications/ "OWASP GenAI Security Project — Top 10 for LLM Applications"
[10]: https://slsa.dev/spec/v1.2/ "SLSA Specification Version 1.2"
