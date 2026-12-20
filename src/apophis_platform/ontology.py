from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any


def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


@dataclass
class OntologyProjection:
    """Append-only local graph projection; source events are never overwritten."""
    nodes: dict[str, dict[str, Any]] = field(default_factory=dict)
    edges: list[dict[str, Any]] = field(default_factory=list)
    event_digests: list[str] = field(default_factory=list)

    def add_node(self, node_type: str, node_id: str, properties: dict[str, Any] | None = None) -> None:
        if not node_type or not node_id:
            raise ValueError("node_identity_required")
        key = f"{node_type}:{node_id}"
        if key in self.nodes and self.nodes[key] != {"type": node_type, "id": node_id, **(properties or {})}:
            raise ValueError("immutable_node_conflict")
        self.nodes[key] = {"type": node_type, "id": node_id, **(properties or {})}

    def add_edge(self, subject: str, predicate: str, object_id: str, properties: dict[str, Any] | None = None) -> None:
        edge = {"subject": subject, "predicate": predicate, "object": object_id, **(properties or {})}
        if edge not in self.edges:
            self.edges.append(edge)

    def ingest_envelope(self, envelope: dict[str, Any]) -> None:
        evidence_id = envelope.get("evidence_id")
        source = envelope.get("source") or {}
        source_id = source.get("source_id") or envelope.get("source_id")
        if not evidence_id or not source_id:
            raise ValueError("source_and_evidence_identity_required")
        self.add_node("Source", source_id, {"source_version": source.get("source_version")})
        self.add_node("Evidence", evidence_id, {
            "schema": envelope.get("schema"),
            "status": envelope.get("status"),
            "class": envelope.get("class"),
            "observed_at": envelope.get("observed_at"),
            "received_at": envelope.get("received_at"),
            "payload_digest": envelope.get("payload_digest"),
            "location_scope": (envelope.get("metadata") or {}).get("location_scope"),
            "lineage_id": (envelope.get("metadata") or {}).get("lineage_id", evidence_id),
            "synthetic": envelope.get("data_classification") == "synthetic" or envelope.get("synthetic") is True,
        })
        self.add_edge(f"Source:{source_id}", "produces", f"Evidence:{evidence_id}")
        metadata = envelope.get("metadata") or {}
        for ref in metadata.get("derivation_refs", []) or []:
            self.add_edge(f"Evidence:{ref}", "derived_to", f"Evidence:{evidence_id}")
        self.event_digests.append(_digest(envelope))

    def link_claim(self, claim_id: str, evidence_id: str, relation: str = "supports") -> None:
        if relation not in {"supports", "contradicts", "derived_from"}:
            raise ValueError("unsupported_claim_relation")
        self.add_node("Claim", claim_id)
        self.add_edge(f"Evidence:{evidence_id}", relation, f"Claim:{claim_id}")

    def independence_groups(self) -> dict[str, set[str]]:
        groups: dict[str, set[str]] = {}
        for node in self.nodes.values():
            if node.get("type") == "Evidence":
                group = node.get("lineage_id") or node["id"]
                groups.setdefault(str(group), set()).add(node["id"])
        return groups

    def detect_conflicts(self, evidence_ids: list[str]) -> list[dict[str, Any]]:
        selected = [self.nodes.get(f"Evidence:{eid}") for eid in evidence_ids]
        selected = [node for node in selected if node]
        conflicts: list[dict[str, Any]] = []
        scopes = {node.get("location_scope") for node in selected}
        if len(scopes - {None}) > 1:
            conflicts.append({"type": "scope_conflict", "evidence_ids": evidence_ids})
        observed = [node.get("observed_at") for node in selected if node.get("observed_at")]
        if len(set(observed)) != len(observed):
            conflicts.append({"type": "duplicate_observation_time", "evidence_ids": evidence_ids})
        groups = [node.get("lineage_id") for node in selected]
        if len(groups) != len(set(groups)):
            conflicts.append({"type": "shared_lineage", "evidence_ids": evidence_ids, "lineage_ids": groups})
        return conflicts

    def export(self) -> dict[str, Any]:
        return {"schema": "apophis.ontology-projection/v2", "append_only": True, "nodes": [self.nodes[key] for key in sorted(self.nodes)], "edges": sorted(self.edges, key=lambda x: json.dumps(x, sort_keys=True)), "event_digests": list(self.event_digests), "external_effect": "none"}
