# Data Intake & Heuristikplan

## Ziel

Heterogene Daten werden zuerst empfangen, unverändert referenziert, klassifiziert und validiert. Erst valide Evidence-Hüllen dürfen in Cross-Modul-Heuristiken einfließen. Kein Eingang führt direkt zu einer externen Aktion.

## Eingangskanäle

| Familie | Beispiele | Empfang in v0.2 | Erste Heuristiken |
|---|---|---|---|
| Akustik/Vibration | Ultraschall, Infraschall, Seismik, Hydroakustik | Envelope + Metadaten | Zeitnähe, Baseline-Abweichung |
| Elektromagnetisch/optisch | Radar, LiDAR, IR, Thermografie, RF | Envelope + Metadaten | Quellenvielfalt, Zeitnähe, Scope |
| Maschinen-/Logiksprachen | Protobuf, MQTT, CAN, Modbus, Graphen, Hashes | Envelope, kein Payload-Execute | Schema, Digest-Duplikat, Provenienz |
| Physikalisch/chemisch/biologisch | Felder, Gas, Wasser, IMU, Biosignale | Envelope + Einheiten | Einheiten, Kalibrierreferenz, Anomalie |
| Zeitreihen/Ereignisse | Logs, Audit, Time-Series, Trajektorien | Envelope + Ereignis-Metadaten | Baseline, Staleness, Ereigniskorrelation |

## Empfangsvertrag

Jeder Eingang benötigt mindestens `record_id`, `source_id`, `family`, `modality`, `observed_at`, `payload`, Klassifikation und Limitierungen. Je Familie kommen Pflichtmetadaten hinzu: Einheit/Kalibrierung, Protokoll/Schema oder Ereignistyp/Scope.

Rohdaten werden nicht ausgeführt. Binär- und Protokolldaten werden zunächst nur als Payload-Referenz/Digest angenommen; Parser und Connectoren benötigen eigene Adapterverträge, Rechte und Tests.

## Heuristikstufen

1. **Integrität:** Digest, Duplikat, Schema, Zeitstempel.
2. **Semantik:** Einheit, Protokoll, Sensor-/Adaptertyp, Scope.
3. **Qualität:** Aktualität, Kalibrierreferenz, fehlende Werte, Baseline.
4. **Korrelation:** zeitliche Nähe und Quellenvielfalt.
5. **Cross-Modul:** mehrere Nordstern-Domänen stützen denselben Claim.
6. **Review:** Heuristik erzeugt einen Hinweis, niemals eine automatische Entscheidung.

Heuristiken liefern Zustände wie `review`, `aligned_for_review` oder `insufficient`, keine Prozentwahrscheinlichkeiten. Ein Anomaliehinweis ist keine Erklärung für die Ursache.

## Roadmap

- **v0.2:** lokale Batch-Aufnahme, normalisierte Envelope, synthetische Heuristiken.
- **v0.3:** Adapter-SDK mit JSON/CSV/NDJSON/GeoJSON und versionierten Schemas.
- **v0.4:** autorisierte Zeitreihen-/Event-Connectoren, Backpressure, Replay und Staleness.
- **v0.5:** föderierte, policy-geprüfte Übergabe; kein zentraler Rohdatenzwang.
- **v0.6:** unabhängige Security-/Datenschutzprüfung und kontrollierte Produktionsprofile.

## Nicht-Ziele

Keine verdeckte Sammlung, keine Personenidentifizierung, keine Funkaufklärung, keine Waffen-/Zielsteuerung, keine automatische Intervention, keine Gesundheits- oder Personenscores ohne gesonderte Rechts- und Governance-Prüfung.
