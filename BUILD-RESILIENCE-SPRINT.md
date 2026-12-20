# Aether Core — Resilience Sprint

Dieser Sprint erweitert Build 0.3 um eine lokale, synthetische Integritäts- und Widerspruchsschicht. Er prüft nicht die militärische Wirksamkeit eines C2-Systems. Er prüft Datenherkunft, Payload-Integrität, Signaturkonsistenz, Replay-Schutz, Zeitdrift, gemeinsame Lineage, räumlichen Scope und sichere Degradationszustände.

## Neue Komponenten

`ontology.py` erzeugt eine append-only Graphprojektion für `Source`, `Evidence` und `Claim`. Rohereignisse werden nicht überschrieben. Widerspruchsarten wie `scope_conflict` und `shared_lineage` bleiben als Graphbefunde sichtbar.

`integrity.py` trennt Payload-Digest, synthetische Signaturprüfung, Sequenz-/Nonce-Prüfung und Clock-Skew. Eine gültige Signatur wird nicht als Beweis für die Wahrheit des Inhalts interpretiert.

`degradation.py` erzeugt bei Quarantäne, Zeitdrift, ungelösten Konflikten oder fehlenden Konnektoren einen sicheren Zustand. Der Zustand führt keine externe Aktion aus und verlangt bei Abweichungen menschliche Prüfung.

`adversarial_lab.py` führt fünf synthetische Szenarien aus: gültige Baseline, Replay, signierten Scope-Konflikt, gemeinsame Lineage und Uhr-/Zeit-Spoofing.

## Verifikation

```bash
cd /home/ubuntu/work/apophis-masterplan/european-platform
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 scripts/run_resilience_sprint.py
go test ./...
```

Ergebnisartefakt:

```text
build/resilience-sprint/adversarial-lab-report.json
```

Alle Fixtures tragen `synthetic: true`. Der Testschlüssel ist ausschließlich ein lokaler Fixture-Schlüssel und keine Produktionsauthentisierung. Es gibt keine Live-Konnektoren, keine externen Modellaufrufe, keine Payload-Ausführung und keine operative Aktion.

## Grenzen

Die Signaturprüfung verwendet im Testlauf HMAC als deterministische lokale Demonstration. Ein reales Deployment braucht asymmetrische Schlüssel, Hardware-/KMS-Anbindung, Rotation, Widerruf, Zertifikatsprüfung und unabhängige Sicherheitsprüfung. Die Graphprojektion ist eine lokale Sicht, kein verteilter Graphdienst. Die Szenarien beweisen Testabdeckung im synthetischen Scope, nicht Schutz gegen unbekannte Angriffe.
