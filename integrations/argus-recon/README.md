# Argus Recon / ACE integration

Lokaler, read-only Integrationsblock für automatisierte Datenverarbeitung und erklärbare Anomaliesignale.

## Current scope

- synthetische oder ausdrücklich autorisierte Records;
- Schema-, Zeit-, Einheiten-, Digest- und Scope-Prüfung;
- robuste MAD-basierte Ausreißersignale;
- `pending_human_review` bei Auffälligkeiten;
- `operational_effect: none`;
- kein Scan, kein Payload-Execute, kein Outbound.

Ein Anomaliesignal benennt eine Abweichung von einer definierten Vergleichsbasis. Es bestimmt keine Ursache und löst keine operative Aktion aus.

## Nächster Architektur-Meilenstein

Der nächste Schritt ist das **Aether Evidence Adapter Gateway**. Es führt Normalisierung, Integritätsprüfung, Aktualitätsprüfung, Baseline-Partitionierung und Ontologieprojektion unter einem versionierten Vertrag zusammen. Details und Abnahmekriterien stehen in [`ARCHITECTURE-MILESTONE.md`](ARCHITECTURE-MILESTONE.md).

Die Pipeline prüft jetzt zusätzlich Null-MAD-Basen, negative Werte, nicht endliche Werte, ungültige Schwellenwerte und die Trennung verschiedener Einheiten. Eine Anomalie wird nur innerhalb derselben Metrik, Einheit und Scope-Basis berechnet.
