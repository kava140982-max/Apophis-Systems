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
