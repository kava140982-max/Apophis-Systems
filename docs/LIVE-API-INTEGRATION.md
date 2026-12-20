# Live-API-Integration

Das bereitgestellte Paket enthält 29 Quellen, einen Adaptervertrag und einen Live-Check vom 20.12.2026. In Apophis wird daraus eine maschinenlesbare Registry erzeugt; die Perchance-Oberfläche und Browser-Fetches werden nicht übernommen.

## Statusmapping

| Externer Status | Apophis-Status | Bedeutung |
|---|---|---|
| `measured` | `measured` | Beim Paket-Check wurde ein Abruf protokolliert; nicht automatisch frisch. |
| `unavailable` | `unavailable` | Quelle war beim Check nicht erreichbar. Kein Ersatzwert. |
| `configured` | `configured` | Bild-/Tile-Layer oder Konfiguration, keine Datenevidence. |
| `not_configured` | `not_configured` | Key oder Betreiberkonfiguration fehlt. |

Importbefehl:

```bash
python3 scripts/import_live_api_check.py
```

Die Registry setzt `live_activation: disabled`, `external_effect: none` und `plausibility: not_run`. Ein historischer Live-Check ist ein Provenienzartefakt, keine aktuelle Messung und keine Plausibilitätsstufe.

## Sichere Aktivierung später

Vor einer tatsächlichen Quelle wird ein serverseitiger read-only Adapter mit Allowlist, User-Agent, Timeout, Größenlimit, Rate Limit, Retry-/Backoff-Regel, Cache-/Stale-Regel, Attribution, Datenklassifikation, Löschfrist und Owner-Freigabe benötigt. Keys bleiben ausschließlich in Environment/Vault. Quellen wie Nominatim, Overpass, OpenSky, CoinGecko, NASA Demo-Key und Tankerkönig benötigen zusätzlich ihre jeweiligen Nutzungs- bzw. Rate-Limit-Regeln.

Die zwei im Paket als `unavailable` dokumentierten Quellen werden nicht automatisch als gesund markiert. WMS/Tile-Quellen bleiben Bild-Layer und werden nicht in Evidence-Records umgedeutet. Die Plausibilitätsengine startet erst nach erfolgreichem Adapter-/Replay-Test und nicht beim Quellenimport.
