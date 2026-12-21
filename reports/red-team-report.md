# Red-Team-Bericht: Argus Recon / ACE

## Target Identification

- Repository: `Apophis-Systems`
- Pfad: `integrations/argus-recon`
- Branch / Commit: `main` / `a8965e171a2d33b0d3c607538d2ab7c0a2baf2a6`
- Prüfstand: unveränderte lokale Git-Extraktion des Baseline-Commits
- Reparaturstand: getrennte lokale Arbeitskopie; Änderungen wurden während der Prüfung nicht in den Prüfstand geschrieben
- Testdaten: synthetische Fixtures und begrenzte Negativfälle
- Netzwerk / externe Ziele: nicht verwendet

## Gesamturteil

**RED_TEAM_INCOMPLETE**

Vor der Reparatur wurden drei konkrete, begrenzte Gateway-Integritätslücken reproduziert. Die Reparaturkopie weist diese Fälle nun zurück und bindet ReviewCases an die erzeugten Evidence-IDs. Das Urteil bleibt `RED_TEAM_INCOMPLETE`, weil Authentifizierung, Mandantenisolation, dauerhafte Audit-/Replay-Ablage, KMS/HSM und produktiver Release-Verifier im Target-Scope fehlen oder nicht ausführbar sind. Es wird kein uneingeschränkter Produktions-PASS behauptet.

## Befunde vor Reparatur

1. **RT-GATE-001 — CONFIRMED_VULNERABILITY, Medium:** `public_web` akzeptierte HTTP bzw. nicht erlaubte Hosts. Reproduziert mit `RT-URL-001`; behoben durch HTTPS- und Host-Allowlist.
2. **RT-SCHEMA-001 — CONFIRMED_VULNERABILITY, Medium:** unbekannter `source_type` und ungültiges `observed_at` wurden akzeptiert. Reproduziert mit `RT-TYPE-001` und `RT-TIME-001`; behoben durch Allowlist und RFC3339-Prüfung.
3. **RT-LINK-001 — CONFIRMED_VULNERABILITY, Low:** ReviewCases referenzierten `record_id` statt generierter `evidence_id`. Behoben und durch Regressionstest abgesichert.
4. **RT-OPS-001 — NOT_VERIFIED, Info:** `ReplayStore` ist in-memory. Dauerhafte append-only Speicherung und Restore sind nicht nachgewiesen.
5. **RT-COMP-001 — COMPONENT_NOT_FOUND, Info:** Authentifizierung, Autorisierung, Mandantenisolation, KMS/HSM und produktiver Release-Verifier sind nicht Bestandteil des geprüften Blocks.

## Ausführung und Härtungsnachweis

- Baseline-Argus-Suite: 22 Tests, PASS.
- Reparaturstand-Argus-Suite: 24 Tests, PASS.
- Apophis-Python-Suite: 57 Tests, PASS.
- Security Gate: PASS.
- Go-Suite: PASS.
- `git diff --check`: PASS.

Die vier Negativfälle wurden ausschließlich mit synthetischen Daten lokal ausgeführt. Kein Test kontaktierte ein reales Ziel oder führte eine operative Aktion aus. Einzelheiten stehen in `red-team-test-matrix.md`; die maschinenlesbaren Befunde in `red-team-findings.json`.
