from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Protocol


class Store(Protocol):
    def put(self, key: str, value: dict[str, Any]) -> None: ...
    def get(self, key: str) -> dict[str, Any] | None: ...
    def keys(self) -> list[str]: ...


class InMemoryStore:
    def __init__(self) -> None:
        self._values: dict[str, dict[str, Any]] = {}

    def put(self, key: str, value: dict[str, Any]) -> None:
        self._values[key] = json.loads(json.dumps(value, sort_keys=True))

    def get(self, key: str) -> dict[str, Any] | None:
        value = self._values.get(key)
        return json.loads(json.dumps(value, sort_keys=True)) if value is not None else None

    def keys(self) -> list[str]:
        return sorted(self._values)


class FileStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def put(self, key: str, value: dict[str, Any]) -> None:
        if not key or "/" in key or ".." in key:
            raise ValueError("unsafe_store_key")
        (self.root / f"{key}.json").write_text(json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def get(self, key: str) -> dict[str, Any] | None:
        path = self.root / f"{key}.json"
        if not path.is_file():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def keys(self) -> list[str]:
        return sorted(path.stem for path in self.root.glob("*.json"))


class LogicalStores:
    NAMES = ("raw_evidence_store", "normalized_envelope_store", "ontology_store", "replay_store", "audit_store")

    def __init__(self, backend: type[Store] = InMemoryStore, root: Path | None = None):
        self._stores = {}
        for name in self.NAMES:
            self._stores[name] = backend(root / name if root else None) if backend is FileStore else backend()

    def __getattr__(self, name: str) -> Store:
        if name in self._stores:
            return self._stores[name]
        raise AttributeError(name)
