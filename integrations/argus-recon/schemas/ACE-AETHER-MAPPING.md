# ACE → Aether Mapping v1

| ACE | Aether | Regel |
|---|---|---|
| `research_queries.id` | `EvaluatorRun` / `query_id` | Recherchelauf, Provider und Zeit bleiben erhalten |
| `evidence.id` | `Evidence.evidence_id` | Digest, Quelle, Scope und Status werden übernommen |
| `claims.id` | `Claim.claim_id` | Claim wird mit Evidence-IDs verknüpft |
| `leads.status` | `ReviewCase.review_state` | `qualified` wird im Recon-Profil zu `pending_human_review` |
| `source_url` | `Source.reference` | Nur deklarative Referenz, kein automatischer Folgeabruf |
| `source_hash` | `Evidence.payload_digest` | Präfix `sha256:` ergänzen; Quelle bleibt unverified, wenn nicht corroborated |

## Verbindliche Regeln

- Keine ACE-Statusänderung darf eine operative Aether-Aktion auslösen.
- `qualified` ist ein kommerzieller ACE-interner Status und keine behördliche oder sicherheitsbezogene Freigabe.
- Fehlende Quelle, Zweck, Klassifikation, Zeit oder Digest führt zu `quarantined` oder `not_assessable`.
- Jede Projektion erhält `external_effect: none`.
- Gemeinsame Lineage wird als mögliche Nicht-Unabhängigkeit markiert.
