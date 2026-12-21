# GitPage-Text: Argus Recon / ACE

## Hero

### Evidenz prüfen, bevor aus einem Signal eine Entscheidung wird.

Argus Recon verarbeitet autorisierte Quellen und synthetische Daten zu nachvollziehbaren Evidence Envelopes. Das System markiert auffällige Muster, zeigt Quellen und Einschränkungen und hält die Entscheidung beim Menschen.

**CTA:** Synthetische Demo ansehen

## Was Anomalieerkennung hier bedeutet

Eine Anomalie ist ein Wert, der von einer definierten Vergleichsbasis abweicht. Argus Recon dokumentiert den Wert, die Vergleichsbasis, den Digest, die Zeit und den Scope. Das Ergebnis ist ein Prüfsignal. Es ist keine Ursachenanalyse und kein Einsatzbefehl.

## Der zentrale Grundsatz

> KI kann Ergebnisse erzeugen, deren einzelne Bestandteile formal verifizierbar sind. Daraus entsteht keine universelle Unfehlbarkeit des Gesamtsystems.

Auf unser System bezogen heißt das: Ein Quellen-Hash kann die gespeicherte Fassung einer Quelle prüfen. Ein Schema kann Pflichtfelder erzwingen. Ein Replay-Test kann zeigen, dass ein Verarbeitungslauf reproduzierbar ist. Eine Anomalieprüfung kann eine Abweichung nach einer festgelegten Methode markieren. Keiner dieser Nachweise beweist allein, dass die Quelle wahr ist, dass der Kontext vollständig ist, dass die Vergleichsbasis passend ist oder dass die Gesamtschlussfolgerung richtig ist.

Darum verbindet Argus Recon formale Prüfungen mit Gegen-Evidenz, Aktualität, Scope, Lineage, Quarantäne und menschlicher Review. Unsicherheit bleibt sichtbar.

## Für verantwortete Einsatzumgebungen

Argus Recon ist für Evidence Labs, Resilienzanalysen und autorisierte Lagebildarbeit ausgelegt. Live-Quellen werden nur nach Rechte-, Zweck-, Datenklassen- und Security-Prüfung aktiviert. Externe Aktionen bleiben standardmäßig deaktiviert.

## Proof statt Versprechen

- Jede Evidence trägt Quelle, Zeit, Digest, Scope und Limitierungen.
- Auffällige Werte erhalten ein erklärbares Review-Signal.
- Veraltete oder unvollständige Daten werden nicht stillschweigend als aktuell behandelt.
- Konflikte führen zu Review oder Quarantäne.
- Der geprüfte Output bleibt deklarativ und hat `operational_effect: none`.
