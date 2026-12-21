# Red-Team-Testmatrix

Prüfstand: unveränderte Git-Extraktion von `a8965e1` (vor Härtung). Reparaturstand: lokale Arbeitskopie, nicht Teil des unveränderten Prüfstands.

| ID | Gegenversuch | Status vor Reparatur | Post-Fix-Nachweis |
|---|---|---|---|
| RT-URL-001 | `public_web` mit HTTP | CONFIRMED_VULNERABILITY | `test_public_web_requires_allowlisted_https_host` PASS |
| RT-TIME-001 | ungültiges `observed_at` | CONFIRMED_VULNERABILITY | `test_unknown_type_and_timestamp_fail_closed` PASS |
| RT-TYPE-001 | unbekannter `source_type` | CONFIRMED_VULNERABILITY | `test_unknown_type_and_timestamp_fail_closed` PASS |
| RT-LINK-001 | ReviewCase mit Record-ID statt Evidence-ID | CONFIRMED_VULNERABILITY | Gateway-Regressionstest PASS |
| RT-REPLAY-001 | manipulierte Replay-Eingabe | CONTROL_VERIFIED | `test_replay_is_deterministic_and_detects_poisoning` PASS |
| RT-SCHEMA-002 | fehlende Einheit | CONTROL_VERIFIED | `test_schema_change_missing_required_record_field_fails_closed` PASS |
| RT-CLOCK-001 | Zukunftszeitstempel | CONTROL_VERIFIED | `test_future_clock_skew_is_not_assessable` PASS |
| RT-SIZE-001 | Excerpt über 10.000 Zeichen | CONTROL_VERIFIED | `test_oversized_excerpt_is_not_silently_accepted` PASS |
| RT-AUTH-001 | Authentifizierung | COMPONENT_NOT_FOUND | nicht ausführbar im Target-Scope |
| RT-TENANT-001 | Mandantenisolation | COMPONENT_NOT_FOUND | nicht ausführbar im Target-Scope |
| RT-KMS-001 | KMS/HSM | COMPONENT_NOT_FOUND | Gate dokumentiert, Implementierung fehlt |
| RT-ARCHIVE-001 | produktiver Archiv-/Release-Verifier | COMPONENT_NOT_FOUND | nicht ausführbar im Target-Scope |
