# Architektur-Meilenstein: Aether Evidence Adapter Gateway

## Ziel

ACE-Records werden über einen kontrollierten Gateway in Aether-Evidence überführt. Der Gateway normalisiert Daten, prüft Integrität und Aktualität, trennt inkompatible Vergleichsbases und erzeugt erst danach eine Ontologieprojektion.

```text
ACE source record
  -> schema / type / finite-value gate
  -> digest / duplicate / timestamp gate
  -> metric + unit + scope baseline partition
  -> MAD review signal
  -> Evidence Envelope
  -> Claim / ReviewCase projection
```

## Abnahmekriterien

- gleiche Metrik wird nur mit gleicher Einheit und gleichem Scope verglichen;
- `NaN`, positive und negative Unendlichkeit werden fail-closed abgewiesen;
- negative Messwerte bleiben zulässig;
- eine Null-MAD-Basis erzeugt bei abweichendem Wert ein Review-Signal;
- weniger als drei gültige Werte erzeugen kein Anomaliesignal;
- veraltete oder zukünftige Records fließen nicht in die Vergleichsbasis ein;
- Duplikate werden nicht erneut als Baselinewert verwendet;
- jedes Signal enthält Baseline-Median, MAD, Anzahl, Einheit, Scope und `pending_human_review`;
- jeder Output trägt `operational_effect: none`.

## Was als Nächstes erforderlich ist

1. **Evidence-Gateway:** Exportadapter und Processing Pipeline in einen gemeinsamen versionierten Gateway mit Schema- und Contract-Tests zusammenführen.
2. **Provenienz:** `authorization_ref`, `classification`, `lineage_id`, `retention_policy`, `source_version` und `reference_time` als Pflichtfelder ergänzen.
3. **Qualitätsmodell:** Staleness, Kalibrierreferenz, Einheitenumrechnung und fehlende Werte als getrennte Zustände modellieren.
4. **Baseline-Stewardship:** Baseline-Fenster, Mindeststichprobe, Drift und saisonale Muster konfigurieren. Automatische Baselineänderungen bleiben deaktiviert.
5. **ReviewCase:** Jedes Signal mit Evidence, Gegen-Evidenz, Verarbeitungsrun, Policy-Version und Reviewer verknüpfen.
6. **Reproduzierbarkeit:** Providerantworten, Adapterversion, Policyversion und Eingangs-Digest für Replay speichern.
7. **Resilienztests:** Poisoning, Replay, Clock-Skew, Schemawechsel, Quellenkollision, Provider-Ausfall und Größenlimits ergänzen.
8. **Betriebsgates:** KMS/HSM, append-only Audit, Backup/Restore, Secret-Management und unabhängiges Security Review vor Live-Daten.
9. **Pilotgrenze:** Zuerst synthetisch, dann ausdrücklich autorisierte öffentliche Daten. Behörden-/militärische Daten benötigen einen separaten Zweck-, Rechte-, Security- und Legal-Review.

Ein MAD-Ausreißer ist ein Hinweis auf Abweichung. Er ist weder eine Ursachenanalyse noch eine Gefahrenbewertung und darf keinen operativen Ablauf auslösen.
