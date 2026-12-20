from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from .ingestion import receive_batch


@dataclass(frozen=True)
class AdapterSpec:
    adapter_id: str
    family: str
    transport: str
    formats: tuple[str, ...]
    live_enabled: bool = False


class AdapterError(ValueError):
    pass


def parse_payload(text: str, fmt: str) -> list[dict[str, Any]]:
    if fmt == "json":
        value = json.loads(text)
        return value if isinstance(value, list) else [value]
    if fmt == "ndjson":
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    if fmt == "csv":
        return list(csv.DictReader(io.StringIO(text)))
    if fmt == "geojson":
        value = json.loads(text)
        return value.get("features", [])
    raise AdapterError(f"unsupported_format:{fmt}")


def read_local(path: Path, fmt: str, *, adapter_id: str = "file-local") -> dict[str, Any]:
    if not path.is_file():
        raise AdapterError(f"file_not_found:{path}")
    return {"adapter_id": adapter_id, "transport": "local_file", "format": fmt, "records": parse_payload(path.read_text(encoding="utf-8"), fmt), "external_effect": "none"}


def read_http(url: str, fmt: str, *, allowlist: tuple[str, ...] = (), timeout: int = 5, max_bytes: int = 1_000_000, authorized: bool = False) -> dict[str, Any]:
    """Read-only HTTP ingress. Disabled unless the caller explicitly supplies authorization and an allowlist."""
    parsed = urlparse(url)
    if parsed.scheme != "https":
        raise AdapterError("https_required")
    if not authorized:
        raise AdapterError("owner_authorization_required")
    if allowlist and parsed.hostname not in allowlist:
        raise AdapterError("url_not_allowlisted")
    request = Request(url, headers={"Accept": "application/json,text/csv,application/geo+json", "User-Agent": "ApophisReadOnlyAdapter/0.2"}, method="GET")
    with urlopen(request, timeout=min(timeout, 15)) as response:
        content = response.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise AdapterError("max_bytes_exceeded")
    return {"adapter_id": "http-readonly", "transport": "https", "format": fmt, "url_host": parsed.hostname, "records": parse_payload(content.decode("utf-8"), fmt), "external_effect": "none"}


def ingest_from_adapter(adapter_output: dict[str, Any], *, authorized: bool = True) -> dict[str, Any]:
    records = []
    for index, item in enumerate(adapter_output.get("records", [])):
        if not isinstance(item, dict):
            records.append({"record_id": f"invalid-{index}", "source_id": adapter_output.get("adapter_id", "unknown"), "family": "unknown", "modality": "unknown", "observed_at": "invalid", "payload": item, "classification": "unknown", "class": "unavailable"})
        else:
            records.append(item)
    return receive_batch(records, authorized=authorized)


def synthetic_catalog() -> dict[str, Any]:
    """Return one deterministic record shape for every supported family."""
    return {"records": [
        {"record_id":"syn-acoustic","source_id":"synthetic-acoustic","family":"acoustic_vibration","modality":"seismic","observed_at":"2026-12-20T12:00:00Z","payload":{"amplitude":0.2},"classification":"synthetic","class":"simulated","metadata":{"unit":"mm/s","sample_rate_hz":100,"location_scope":"fixture"}},
        {"record_id":"syn-optical","source_id":"synthetic-optical","family":"electromagnetic_optical","modality":"radar","observed_at":"2026-12-20T12:00:01Z","payload":{"points":3},"classification":"synthetic","class":"simulated","metadata":{"sensor_type":"SAR","unit_or_band":"GHz","location_scope":"fixture"}},
        {"record_id":"syn-machine","source_id":"synthetic-machine","family":"machine_logic","modality":"mqtt","observed_at":"2026-12-20T12:00:02Z","payload":{"state":"ok"},"classification":"synthetic","class":"calculated","metadata":{"schema_or_protocol":"mqtt-envelope","producer":"fixture"}},
        {"record_id":"syn-physical","source_id":"synthetic-physical","family":"physical_chemical_biological","modality":"water-quality","observed_at":"2026-12-20T12:00:03Z","payload":{"value":7.2},"classification":"synthetic","class":"measured","metadata":{"unit":"pH","calibration_ref":"fixture-cal","location_scope":"fixture"}},
        {"record_id":"syn-event","source_id":"synthetic-events","family":"temporal_event","modality":"log","observed_at":"2026-12-20T12:00:04Z","payload":{"event":"heartbeat"},"classification":"synthetic","class":"measured","metadata":{"event_type":"heartbeat","location_scope":"fixture"}}
    ], "adapter_id": "synthetic-catalog", "transport": "synthetic", "format": "json", "external_effect": "none"}
