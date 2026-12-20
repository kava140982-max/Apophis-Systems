# A+B in Go — Adapterkern und synthetischer Lasttest

## A — Adapter-/Ingestion-Kern

`internal/ingest` definiert einen Go-Record, erzeugt eine einheitliche Evidence Envelope, berechnet einen SHA-256-Payload-Digest, validiert Pflichtfelder und verhindert Payload-Ausführung. Alle fünf Datenfamilien werden synthetisch erzeugt und konform empfangen.

## B — Betriebs- und Lastprüfung

`cmd/apophis-loadtest` prüft:

- 100 bis 10.000 synthetische Events
- bounded queue und Backpressure
- mehrere Consumer-Worker
- Durchsatz
- p50/p95/p99-Latenz
- maximale Queue-Tiefe
- Rejected/Accepted
- Replay aus serialisierten Envelopes
- Sicherheitsinvarianten `external_effect: none`, `payload_execution: false`

Beispiel:

```bash
go test ./...
go run ./cmd/apophis-loadtest -events 10000 -workers 4 -queue 1024
```

Die erste Messung ist ein Funktions- und Lastbaseline-Test, keine Produktions-SLO-Zusage. Für belastbare Aussagen müssen Eventgrößen, Burstprofile, Hardware, Containerlimits und persistenter Transport ergänzt werden.

## Bewusst noch nicht enthalten

- kein Dashboard
- kein Kafka-/NATS-/Redpanda-Betrieb
- kein Protobuf-Generator, solange der Envelope nach dem Lastprofil nicht versioniert ist
- keine Live-Hardware- oder RF-Anbindung
- keine Plausibilitätsstufen für die neuen Go-Adapterdaten
