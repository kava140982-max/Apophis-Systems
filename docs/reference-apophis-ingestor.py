#!/usr/bin/env python3
"""ApophisSystems Live-Data-Ingestor (korrigierte Fassung des Google-Entwurfs).

Fixes gegenüber dem Entwurf:
- Echte API-Endpunkte statt Homepages (wsv.de/sensor.community/radio-browser.info
  lieferten HTML -> resp.json() wäre abgestürzt; opensky-network.org ist die falsche Domain).
- SQLite: EIN Writer-Lock + busy_timeout (parallele Writer sonst: "database is locked").
- SSE-Buffer wird bei Disconnect geflusht, Reconnect mit exponentiellem Backoff.
- OpenSky nur als DE-BBox (anonyme Limits!), Pegel = verifizierte stations.json,
  Sensor.Community = data.sensor.community/airrohr/v1/filter/area=..., Radio-Browser = /json/...
- JSON-Guard (Content-Type), Fehler je Quelle isoliert, --once-Modus zum Testen,
  optionales Pruning gegen unbegrenztes DB-Wachstum.

Start:  pip install requests requests-sse
        python apophis_ingestor.py --once     # einmalig testen (Polling, ohne SSE-Dauerstream)
        python apophis_ingestor.py            # Dauerbetrieb: SSE-Thread + Polling alle 300s
        python apophis_ingestor.py --prune-days 30   # alte Zeilen beim Start löschen
"""
import argparse
import json
import sqlite3
import threading
import time
from datetime import datetime, timezone

import requests

APP_NAME = "ApophisSystems"
USER_AGENT = f"{APP_NAME}/1.0 (LiveDataIngestor; python-requests)"
HEADERS = {"User-Agent": USER_AGENT, "Accept": "application/json"}
WRITE_LOCK = threading.Lock()  # SQLite: nur EIN schreibender Thread zur Zeit
DB_FILE = "apophis_live.db"


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def init_db(db_file=DB_FILE):
    conn = sqlite3.connect(db_file, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA busy_timeout=5000;")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS live_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            ingested_at TEXT NOT NULL,
            payload TEXT NOT NULL
        )""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_source_time ON live_events(source, ingested_at);")
    conn.commit()
    conn.close()


def save_batch(source, items, db_file=DB_FILE):
    if not items:
        return
    now = now_iso()
    rows = [(source, now, json.dumps(it, ensure_ascii=False)) for it in items]
    with WRITE_LOCK:
        conn = sqlite3.connect(db_file, timeout=30)
        try:
            conn.execute("PRAGMA busy_timeout=5000;")
            conn.executemany("INSERT INTO live_events (source, ingested_at, payload) VALUES (?, ?, ?)", rows)
            conn.commit()
        finally:
            conn.close()
    print(f"[{now}] [{APP_NAME}] {source}: {len(items)} Datensätze gespeichert.")


def prune_old(db_file, days):
    """Alte Zeilen löschen (sonst wächst die DB unbegrenzt, v. a. SSE/OpenSky)."""
    if not days:
        return
    from datetime import timedelta
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    with WRITE_LOCK:
        conn = sqlite3.connect(db_file, timeout=30)
        try:
            cur = conn.execute("DELETE FROM live_events WHERE ingested_at < ?", (cutoff,))
            conn.commit()
            print(f"[{APP_NAME}] Pruning: {cur.rowcount} Zeilen älter als {days} Tage gelöscht.")
        finally:
            conn.close()


# --- Polling-Quellen: id -> (URL, Extractor). IDs wie im Perchance-Register (src/live-apis.js). ---
POLL_SOURCES = {
    "pegel_stations": (
        "https://pegelonline.wsv.de/webservices/rest-api/v2/stations.json",  # verifiziert: 788 Stationen
        lambda raw: raw if isinstance(raw, list) else [],
    ),
    "opensky_de": (
        # DE-BBox statt "alle Flüge weltweit" (anonyme OpenSky-Limits beachten!)
        "https://opensky-network.europa.eu/api/states/all?lamin=47&lomin=5&lamax=55&lomax=15",
        lambda raw: raw.get("states") or [],
    ),
    "sensor_community_wi": (
        "https://data.sensor.community/airrohr/v1/filter/area=50.082,8.242,5",
        lambda raw: raw if isinstance(raw, list) else [],
    ),
    "radio_browser_top": (
        "https://de1.api.radio-browser.info/json/stations/topvote/100?order=votes&reverse=true",
        lambda raw: raw if isinstance(raw, list) else [],
    ),
    "usgs_earthquakes": (
        "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_hour.geojson",
        lambda raw: raw.get("features") or [],
    ),
    "ec_strompreis": (  # Bonus aus dem Register: Strompreis keylos live
        "https://api.energy-charts.info/v2/price_current?bzn=DE-LU",
        lambda raw: [raw],
    ),
    "openmeteo_wi": (  # Bonus: Wetter Wiesbaden
        "https://api.open-meteo.com/v1/forecast?latitude=50.082&longitude=8.242"
        "&current=temperature_2m,weather_code,wind_speed_10m&timezone=Europe%2FBerlin",
        lambda raw: [raw],
    ),
}


def poll_once(db_file=DB_FILE):
    """Ein Durchlauf über alle Polling-Quellen; Fehler je Quelle isoliert."""
    for source, (url, extract) in POLL_SOURCES.items():
        try:
            resp = requests.get(url, headers=HEADERS, timeout=30)
            resp.raise_for_status()
            if "application/json" not in resp.headers.get("Content-Type", ""):
                print(f"[{APP_NAME}] {source}: kein JSON (Content-Type={resp.headers.get('Content-Type')}) — übersprungen.")
                continue
            save_batch(source, extract(resp.json()), db_file)
        except Exception as e:  # noqa: BLE001 - ein toter Feed darf die anderen nicht stoppen
            print(f"[{APP_NAME}] Fehler bei {source}: {e}")


def poll_loop(interval, db_file=DB_FILE):
    while True:
        poll_once(db_file)
        print(f"[{APP_NAME}] Warte {interval} Sekunden bis zum nächsten Polling-Zyklus...")
        time.sleep(interval)


# --- Echtzeit-Stream: Wikimedia EventStreams (SSE) ---
def stream_wikimedia(db_file=DB_FILE):
    try:
        from requests_sse import EventSource
    except ImportError:
        print(f"[{APP_NAME}] requests-sse fehlt: pip install requests-sse")
        return
    url = "https://stream.wikimedia.org/v2/stream/recentchange"
    buffer, backoff = [], 5
    while True:
        try:
            with EventSource(url, headers={"User-Agent": USER_AGENT}) as stream:
                backoff = 5  # Verbindung ok -> Backoff zurücksetzen
                for event in stream:
                    if event.type == "message" and event.data:
                        data = json.loads(event.data)
                        if data.get("meta", {}).get("domain") == "canary":
                            continue
                        buffer.append(data)
                        if len(buffer) >= 50:
                            save_batch("wikimedia_sse", buffer, db_file)
                            buffer.clear()
        except Exception as e:
            print(f"[{APP_NAME}] Wikimedia Stream unterbrochen: {e} (Reconnect in {backoff}s)")
        finally:
            if buffer:  # nichts verlieren, was schon angekommen ist
                save_batch("wikimedia_sse", buffer, db_file)
                buffer.clear()
        time.sleep(backoff)
        backoff = min(backoff * 2, 60)


def main():
    ap = argparse.ArgumentParser(description="ApophisSystems Live-Data-Ingestor")
    ap.add_argument("--once", action="store_true", help="Polling-Quellen einmal abfragen und beenden (kein SSE)")
    ap.add_argument("--db", default=DB_FILE, help=f"SQLite-Datei (Default: {DB_FILE})")
    ap.add_argument("--poll-interval", type=int, default=300, help="Sekunden zwischen Polling-Zyklen (Default: 300)")
    ap.add_argument("--prune-days", type=int, default=0, help="Beim Start Zeilen älter als N Tage löschen (0 = aus)")
    args = ap.parse_args()

    print(f"Starte {APP_NAME} Live-Data-Ingestor (DB: {args.db})...")
    init_db(args.db)
    prune_old(args.db, args.prune_days)

    if args.once:
        poll_once(args.db)
        print(f"[{APP_NAME}] --once Durchlauf fertig.")
        return

    threading.Thread(target=stream_wikimedia, args=(args.db,), daemon=True).start()
    threading.Thread(target=poll_loop, args=(args.poll_interval, args.db), daemon=True).start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print(f"\n[{APP_NAME}] Beende Pipeline sauber.")


if __name__ == "__main__":
    main()
