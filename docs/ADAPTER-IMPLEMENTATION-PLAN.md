# Adapter-Implementierungsplan — Synthetic First

## Reihenfolge

1. **Adaptervertrag:** Jede Quelle liefert Records; der Kern erzeugt eine einheitliche `ingestion-envelope`.
2. **Formatparser:** JSON, NDJSON, CSV, GeoJSON; binäre/protokollbasierte Daten zunächst als deklarierte Envelope, nie als ausführbaren Befehl.
3. **Familienadapter:** Akustik/Vibration, elektromagnetisch/optisch, Maschinen-/Logikprotokolle, physikalisch/chemisch/biologisch, Zeitreihen/Ereignisse.
4. **Synthetic Conformance:** Jede Familie muss mindestens einen synthetischen Record empfangen und alle Gates passieren.
5. **Read-only Live-Transport:** Der HTTPS-Adapter ist konfigurationsgebunden, allowlist-, Timeout- und Größen-begrenzt und benötigt explizite Betreiberautorisierung.
6. **Replay und Betrieb:** Erst nach erfolgreichem Synthetic Conformance kommen Replay, Backpressure, Staleness, Rate Limits, Audit und Fehlersemantik.
7. **Plausibilitätsstufen:** Erst wenn alle Adapterfamilien empfangen, normalisiert und getestet sind, wird die Plausibility Engine auf den neuen multimodalen Bestand angewendet.

## Adapterstatus

- **Aktiv:** lokale Dateien und synthetischer Katalog.
- **Konfigurierbar, standardmäßig aus:** HTTPS read-only für JSON/NDJSON/CSV/GeoJSON.
- **Gate-only:** Audio-/Vibrationssensoren, Radar/LiDAR/IR/RF, MQTT/CAN/Modbus, chemische/biologische Sensoren. Dafür fehlen jeweils reale Sensor-, Betreiber-, Rechts- und Sicherheitsnachweise.

## Sicherheitsregeln

- Kein Payload-Execute und kein Command-Path.
- Keine verdeckte Funk-, Audio-, Kamera- oder Biosignalsammlung.
- Keine Personenidentifizierung oder Personenbewertung.
- Keine Live-Aktivierung ohne URL-/Quellen-Allowlist, Datenowner, Klassifikation, Aufbewahrung, Datenschutz-/Security-Review und `external_effect: none`.
- Plausibilität bleibt bis nach Synthetic Conformance auf `not_run`.
