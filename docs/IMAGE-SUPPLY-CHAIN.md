# Image-Supply-Chain

## Verifiziert

- `postgres:16.4@sha256:e62fbf9d3e2b49816a32c400ed2dba83e3b361e6833e624024309c35d334b412` wurde am Marathon-Lauftag aus der Docker-Registry-Manifestantwort ermittelt und in Compose sowie Kubernetes eingetragen.

## Noch offen vor einem echten Deployment

- Das verwendete MinIO-Image ist auf einen versionierten Release-Tag festgelegt, aber in dieser Sandbox konnte für die offizielle Registry kein verifizierbarer Manifest-Digest abgerufen werden. Es darf deshalb vor einem produktionsnahen Deployment nicht als abgeschlossen gelten.
- Die internen Images `apophis/aether-core` und `apophis/go-ingest` brauchen nach dem ersten signierten Build jeweils einen veröffentlichten Digest. Tags allein reichen für ein Deployment nicht.
- Der Release-Gate muss diese drei Images vor Deployment gegen eine freigegebene Digest-Allowlist prüfen.

Diese offene Position ist absichtlich sichtbar. Ein unbekannter oder nicht verifizierter Digest wird nicht durch einen fremden Mirror-Digest ersetzt.
