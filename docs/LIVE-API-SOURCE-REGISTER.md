# Live-API-Sammelwerk — Architektur & Quellenregister

Palantir-artig heißt nicht „möglichst viele lose Fetches", sondern:

1. **Ein Register** (`src/live-apis.js`, `SOURCES`) — jede Quelle ist Daten, kein verstreuter Code.
2. **Ein Adapter-Vertrag** — jede Quelle liefert denselben Output (s. u.). Neue Quelle = ein Eintrag + ein `parse`.
3. **Kanonische Records** — alle Quellen sprechen dieselbe Sprache (Entity-Typen wie in Palantirs Ontology).
4. **Sync-Tiers statt „alles bei jedem Aufruf live"** — live / Polling / 0-Uhr-Snapshot je nach Quelle.
5. **Keys nur serverseitig** (Env-Vault). Im Browser gar keine Keys; Key-Quellen sind `not_configured` bis ein Key da ist.
6. **Fail-closed je Quelle** — eine tote API markiert nur ihre Karte (`unavailable`), nie Ersatzwerte erfinden.

## Adapter-Vertrag

```js
{ id, name, cat, kind: "json|csv|geojson|xml|jsonp|wms|tiles", auth: "none|free-key|demo-key",
  sync: "live|poll-15m|poll-1h|daily-snapshot", entity: "Price|Warning|Station|...",
  url: string | ({ctx,keys}) => string, attribution, noteText?,
  parse: (text, {ctx,keys}) => ({ count, lines: ["Sample-Zeilen"], records: [canonical] }) }
```

`fetchSource(src, {fetchFn, keys, ctx})` → immer `{status: measured|unavailable|not_configured|configured, ms, via, bytes, count, lines, records}`.
`fetchFn(url) -> {text, via}` wird injiziert: hier `direct` → `superFetch`-Fallback (Perchance); im anderen System: eigener Server-Proxy bzw. serverseitiges `fetch` (kein CORS-Problem).

Kanonischer Record: `{entity, label, value?, unit?, lat?, lon?, ts?}` + Provenance aus dem Ergebnis (`status, via, ms, bytes, url, at`).

## Sync-Tiers (der wichtigste Effizienz-Hebel)

| Tier | Wann | Beispiele |
|---|---|---|
| `live` | nur bei Bedarf/frisch (Karte, Position) | Overpass-Ausschnitt, ISS, Nominatim, ÖPNV |
| `poll-15m` / `poll-1h` | serverseitig im Intervall pollen + cachen | Strompreis, Open-Meteo, DWD-Warnungen, Pegel, Börse |
| `daily-snapshot` | 0-Uhr-Abgleich (wie im Haupt-App-Flow) | Wiesbaden-CSV, GovData, Kommunen-GeoJSON, Piveau |
| Bild-Layer (`configured`) | nie fetchen, nur als Karten-Overlay | WMS Wiesbaden, OSM-Kacheln |

**Regel:** Im Produktivsystem pollt ein Backend-Job (Cron/Worker) die `poll-*`-Quellen und schreibt Records in DB/Cache; das Frontend liest nur noch Cache. Rate-Limits + ToS der Anbieter sind die harte Grenze (Overpass: kleine BBoxen; CoinGecko ohne Key: ~5–15/min; Nominatim: Usage-Policy, kein Scraping; OpenSky anonym: stark limitiert).

## Warum so — und was Palantir anders machen würde

| Palantir-Baustein | Hier |
|---|---|
| Datasets / Connectors | `SOURCES`-Register + `fetchSource` |
| Ontology (Objekteigenschaften) | `entity`-Typen + kanonische Records (Evidence-Labels wie im Bestand: `measured/calculated/unavailable/not_configured/...`) |
| Pipelines / Scheduling | Sync-Tiers (live/poll/snapshot) — hier manuell/Per-Button, produktiv: Cron/Queue |
| Actions / Write-Gate | bleibt bewusst **proposal-only** (`execution_allowed=false` im Bestand) — auch im Sammelwerk kein Write-Pfad |
| Secrets | Keys serverseitig (Env), nie im Client/Browser-Storage |

## Quellen im Register (Stand 2026-12-20, live verifiziert, wenn nicht anders markiert)

- **Börse:** Yahoo DAX-Chart (inoffiziell → Proxy/Server empfohlen) · EZB-EuroFXRef XML · CoinGecko BTC/ETH EUR
- **Wetter/Umwelt:** Open-Meteo Forecast + Luftqualität (CAMS) · DWD-Warnungen `warnings.json` (JSONP — Wrapper strippen!)
- **Energie:** Fraunhofer Energy-Charts `v2/price_current?bzn=DE-LU` (Strompreis EUR/MWh) + `v2/public_power?country=de` · SMARD/BNetzA = Key-Roadmap (s. u.)
- **Wasser:** WSV Pegelonline `stations.json` (788 Stationen, verifiziert) — Messwerte-Route `…/stations/{uuid}/measurements.json?includeTimeseries=true&includeCurrentMeasurement=true` laut Doku, hier lieferte sie 404 → vor Produktivnutzung gegen die aktuelle WSV-Doku abgleichen (Adapter-URL ist zentral änderbar)
- **Mobilität:** OSM Overpass (`charging_station`, BBox) · OSM-Kacheln FOSSGIS · transport.rest + OpenSky = öffentlich, aus Perchance-Proxy nicht erreichbar → serverseitig testen (`unverified`)
- **Wiesbaden/GovData:** Piveau-Suche · Ladesäulen-CSV (BNetzA via Open Data WI, CC-BY) · GovData CKAN `package_search` · Kommunen-GeoJSON (Meerbusch, Grevenbroich) · WMS e-mobil/Ortsbezirke
- **Warnungen/Geo:** USGS Erdbeben-GeoJSON · Nominatim-Geocoding
- **Weltraum/Netze:** ISS-Position (wheretheiss) · NASA NeoWs (`DEMO_KEY`-Platzhalter — eigenen Key serverseitig eintragen) · RIPEstat AS3320
- **Benzin:** Tankerkönig-Adapter (`list.php?…&apikey=`) — kostenloser Key nötig; ohne Key `not_configured`
- **Streams & Sensoren:** Wikimedia EventStreams (`stream.wikimedia.org/v2/stream/recentchange`, SSE — Browser-Sample hier, Dauerbetrieb serverseitig) · Sensor.Community (`data.sensor.community/airrohr/v1/filter/area=lat,lon,dist`, verifiziert) · Radio-Browser (`de1.api.radio-browser.info/json/stations/topvote/...`, verifiziert)
- **Python-Pipeline (für ein anderes System):** `src/tools/apophis_ingestor.py` — korrigierter Ingestor (SSE-Thread + Polling, SQLite-WAL mit Writer-Lock, `--once`-Testmodus, `--prune-days`). Ersetzt einen fehlerhaften Google-Entwurf (Homepage-URLs statt APIs, falsche OpenSky-Domain, SQLite-Lock-Risiko) durch die hier verifizierten Endpunkte.

## Neue Quelle hinzufügen (4 Schritte)

1. Endpunkt per Server-`GET` testen (Status, Größe, CORS falls Browser). Kein Key? → `auth:"none"`.
2. Eintrag in `SOURCES` mit `id/name/cat/sync/entity/attribution` + `parse`, der `count/lines/records` (kanonisch) liefert.
3. Sync-Tier wählen: klein+teuer/selten geändert → `poll-*`/`daily-snapshot`; nie „alles live bei jedem Seitenaufruf".
4. Browser lädt die Karte automatisch (Register-getrieben) — kein UI-Code nötig. Fehlschlag = `unavailable`, kein Fake-Ersatz.

## Roadmap (Key-Quellen, im anderen System serverseitig einhängen)

- **Tankerkönig/MTS-K** (Benzinpreise): kostenloser Key → `keys.tankerkönig` serverseitig. Adapter ist fertig.
- **SMARD** (BNetzA-Strompreis/Marktdaten): kostenloser API-Token → Adapter analog Tankerkönig (Energy-Charts oben ist schon keylos live).
- **ENTSO-E Transparency** (europäische Strompreise): Token nötig.
- **Destatis GENESIS / Bundesbank-Zeitreihen**: teils Key/Registrierung — als `daily-snapshot` einplanen.
- **Deutsche Bahn RIS**: Zugang nötig; transport.rest bleibt die keylose Zwischenlösung (ÖPNV-Stationen/Abfahrten).
