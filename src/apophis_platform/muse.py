from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Protocol

LEVELS = ("Plausibel", "Plausibel mit Einschränkung", "Offen / nicht entscheidbar", "Unplausibel", "Widerlegt im geprüften Scope", "Nicht bewertbar")
_ALLOWED_DOWNGRADES = {(a, b) for a in LEVELS for b in LEVELS if LEVELS.index(b) >= LEVELS.index(a)}


class PolicyViolationError(ValueError):
    pass


class MuseProvider(Protocol):
    provider_id: str
    model_version: str

    def synthesize(self, input_artifact: dict[str, Any]) -> dict[str, Any]: ...


def _digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class DeterministicSyntheticMuse:
    provider_id: str = "deterministic-synthetic-muse"
    model_version: str = "fixture-v1"

    def synthesize(self, input_artifact: dict[str, Any]) -> dict[str, Any]:
        level = input_artifact.get("input_plausibility")
        refs = input_artifact.get("evidence_refs")
        if level not in LEVELS or not isinstance(refs, list) or not refs:
            raise PolicyViolationError("invalid_muse_input")
        contra = list(input_artifact.get("contra_evidence") or [])
        output_level = "Plausibel mit Einschränkung" if level == "Plausibel" and contra else level
        return {
            "schema": "apophis.muse-synthesis/v1",
            "claim_draft": input_artifact.get("claim", ""),
            "why": input_artifact.get("why", "Code-basierte Bewertung übernommen."),
            "contra_evidence": contra,
            "next_check": input_artifact.get("next_check", "Neue unabhängige Evidenz prüfen."),
            "input_plausibility": level,
            "output_plausibility": output_level,
            "evidence_refs": refs,
            "provider_id": self.provider_id,
            "model_version": self.model_version,
            "prompt_digest": _digest(input_artifact),
            "operational_effect": "none",
        }


class MuseSynthesizer:
    def __init__(self, provider: MuseProvider):
        self.provider = provider

    def synthesize(self, input_artifact: dict[str, Any]) -> dict[str, Any]:
        result = self.provider.synthesize(dict(input_artifact))
        if result.get("schema") != "apophis.muse-synthesis/v1":
            raise PolicyViolationError("invalid_muse_schema")
        before = input_artifact.get("input_plausibility")
        after = result.get("output_plausibility")
        if before not in LEVELS or after not in LEVELS or (before, after) not in _ALLOWED_DOWNGRADES:
            raise PolicyViolationError("muse_anti_escalation_violation")
        if result.get("operational_effect") != "none" or result.get("output_plausibility") in {"measured", "corroborated"}:
            raise PolicyViolationError("muse_operational_or_status_violation")
        if set(result.get("evidence_refs") or []) - set(input_artifact.get("evidence_refs") or []):
            raise PolicyViolationError("muse_added_evidence")
        return result

    @staticmethod
    def serialize(artifact: dict[str, Any]) -> bytes:
        return (json.dumps(artifact, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode("utf-8")

    @staticmethod
    def replay(raw: bytes, expected_input_digest: str | None = None) -> dict[str, Any]:
        artifact = json.loads(raw.decode("utf-8"))
        if artifact.get("schema") != "apophis.muse-synthesis/v1" or artifact.get("operational_effect") != "none":
            raise PolicyViolationError("invalid_replay_artifact")
        if expected_input_digest and artifact.get("prompt_digest") != expected_input_digest:
            raise PolicyViolationError("replay_input_digest_mismatch")
        return artifact
