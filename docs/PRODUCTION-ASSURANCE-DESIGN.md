# Produktionsentwurf für die Assurance-Betriebsfähigkeit

## Baseline und Ziel

Dieser Entwurf baut auf der technischen Baseline `973a4f7c5c6bddc0630f969f5063fcf5004f394f` auf. Die Baseline bleibt unverändert. Der nächste Arbeitsblock behandelt ausschließlich dauerhafte Schlüsselverwaltung, persistente Audit-Evidenz und Wiederanlauf nach Ausfällen.

Das Zielsystem darf nach einem Neustart keine alte Freigabe erneut verwenden, keine unbestätigte Evidenz als vertrauenswürdig markieren und keine Lücke im Audit-Ledger stillschweigend überspringen. Jeder Wiederanlauf endet entweder in einem nachweisbaren `READY`-Zustand oder in `QUARANTINED` beziehungsweise `DEGRADED_READ_ONLY`.

Der Assurance-Kern bleibt ohne direkte Aktor- oder Produktionsfreigabe. KMS/HSM, Datenbank und Object Storage werden über schmale Adapter angebunden. Ein Adapterfehler führt zu einem definierten Fehlerzustand und nicht zu einem lokalen Fallback mit unbekanntem Schlüsselmaterial.

## Zielarchitektur

```text
                 +-----------------------------+
                 | KMS/HSM                     |
                 | key generation/sign/verify  |
                 | policy/audit/rotation       |
                 +--------------+--------------+
                                |
                         KMS adapter API
                                |
+----------------+      +-------v--------+      +-------------------+
| Ingestion      +----->+ Assurance Core +----->+ PostgreSQL         |
| adapters       |      | state machine  |      | audit + outbox     |
+----------------+      +-------+--------+      +---------+---------+
                                |                         |
                                |                         v
                                |                +-------------------+
                                +--------------->+ Anchor Store      |
                                                 | immutable object  |
                                                 | / external anchor |
                                                 +-------------------+

             Startup / recovery coordinator reads all three trust roots:
             KMS key state, DB audit state, and durable recovery journal.
```

### Vertrauensgrenzen

| Grenze | Eingabe | Erfolgsbedingung | Fehlerzustand |
|---|---|---|---|
| KMS/HSM-Adapter | `key_id`, Operation, Payload-Digest | authentisierte Antwort mit KMS-Key-Version | `KEY_SERVICE_UNAVAILABLE` |
| Audit-Writer | Event und erwarteter Vorhash | genau eine durable Ledger-Zeile | `AUDIT_WRITE_BLOCKED` |
| Anchor-Writer | Segment-Hash und Sequenz | bestätigter Anchor mit Version | `ANCHOR_PENDING` |
| Recovery-Coordinator | Journal, Ledger, Key-Status | konsistenter Replay bis Checkpoint | `RECOVERY_QUARANTINE` |
| Decision-Orchestrator | validierte Evidence und Approval | nur `ALLOW_SIMULATION` | `DENY` |

## 1. Dauerhafte Schlüsselverwaltung und KMS/HSM-Anbindung

### 1.1 Schlüsselrollen

Apophis verwendet getrennte Schlüsselrollen. Ein Schlüssel darf nicht mehrere Rollen übernehmen.

| Rolle | Zweck | Exportierbar | Rotation |
|---|---|---:|---|
| `evidence-signing` | Signatur von Evidenzpaketen | nein | 90 Tage oder Incident |
| `audit-anchor-signing` | Signatur von Ledger-Segmenten und Checkpoints | nein | 180 Tage oder Incident |
| `manifest-signing` | Signatur von Release- und Testmanifesten | nein | pro Release oder 180 Tage |
| `transport-auth` | mTLS-Client-Identität zum KMS/HSM | nein | 90 Tage |
| `backup-wrap` | Umschlagsschlüssel für verschlüsselte Backups | nein | 180 Tage |

Payload-Verschlüsselungsschlüssel werden nicht in der Applikation erzeugt. Die Anwendung erhält höchstens einen kurzlebigen Handle oder eine KMS-Operation mit Digestbindung.

### 1.2 Schlüsselzustände

```text
REQUESTED -> PROVISIONED -> ACTIVE -> RETIRING -> RETIRED
                    |          |
                    +--------> REVOKED
```

- `REQUESTED`: Genehmigte Anforderung liegt vor.
- `PROVISIONED`: KMS/HSM hat die Key-Version erzeugt und die Public-Metadaten registriert.
- `ACTIVE`: Neue Signaturen sind erlaubt.
- `RETIRING`: Keine neuen Signaturen. Verifikation bereits akzeptierter Artefakte bleibt erlaubt.
- `RETIRED`: Verifikation nur nach expliziter Retention-Policy.
- `REVOKED`: Verifikation schlägt fehl. Betroffene Evidenz wird zur Revalidierung markiert.

Ein Statuswechsel benötigt `key_id`, `key_version`, Actor, Zweck, Zeit, vorherigen Status und eine KMS-/HSM-Transaktionsreferenz. Die Applikation darf den Status nicht allein lokal ändern.

### 1.3 Adaptervertrag

Der produktive Code erhält eine abstrakte Schnittstelle. Der lokale Adapter darf nur für Tests verwendet werden.

```python
class KeyService(Protocol):
    def get_public_key(self, key_id: str, version: int) -> PublicKeyRecord: ...
    def sign_digest(self, key_id: str, version: int, digest: bytes) -> SignatureResult: ...
    def verify(self, key_id: str, version: int, digest: bytes, signature: bytes) -> VerifyResult: ...
    def key_status(self, key_id: str, version: int) -> KeyStatus: ...
    def request_rotation(self, key_id: str, reason: str, actor: str) -> RotationRequest: ...
```

Der Vertrag erzwingt:

- algorithmische Allowlist, zunächst Ed25519 für Evidenzsignaturen;
- feste Digest-Länge und keine freie Nachrichtensignatur im Assurance-Core;
- Key-ID plus monotone Key-Version;
- Timeout, Retry-Limit und eindeutige Idempotency-ID;
- keine Rückgabe privater Schlüssel;
- keine automatische Umleitung auf einen anderen Schlüssel;
- Audit-Ereignis für jede Signatur, Verifikation, Rotation und Widerruf.

### 1.4 Signaturprotokoll

Ein signiertes Artefakt bindet mindestens:

```json
{
  "schema": "apophis.signed-evidence/v2",
  "key_id": "evidence-signing-prod",
  "key_version": 7,
  "algorithm": "Ed25519",
  "tenant_id": "local-synthetic",
  "purpose": "synthetic-assurance",
  "payload_digest": "sha256:...",
  "evidence_id": "ev-...",
  "run_id": "run-...",
  "issued_at": "...",
  "expires_at": "...",
  "signature": "base64..."
}
```

Die Signatur wird über kanonische Bytes aller Felder außer `signature` berechnet. Die Verifikation prüft zuerst Schema, Größen, Ablauf, Zweck, Key-Status und Digest. Erst danach wird die kryptografische Signatur verifiziert.

### 1.5 Rotation und Widerruf

Rotation ist ein kontrollierter Ablauf:

1. Rotation als Änderung mit Zweck, Owner und Ablauf planen.
2. Neue KMS/HSM-Key-Version erzeugen.
3. Public-Key-Metadaten in der Key Registry speichern.
4. KMS-Status und Registry-Status vergleichen.
5. Canary-Signatur und Verifikation ausführen.
6. Neue Signaturen auf die neue Version umstellen.
7. Alte Version auf `RETIRING` setzen.
8. Retention- und Replay-Fenster abwarten.
9. Alte Version auf `RETIRED` setzen.

Bei kompromittiertem Schlüssel:

1. KMS/HSM sofort widerrufen.
2. Quelle, Key-Version, Zeitfenster und Evidence-IDs ermitteln.
3. Betroffene Artefakte in `REVALIDATION_REQUIRED` überführen.
4. Quelle bis zur neuen Schlüsselverteilung sperren.
5. Neue Signaturen erzeugen. Alte Artefakte nicht überschreiben.
6. Incident und Revalidierungsbericht im Audit-Ledger verankern.

### 1.6 Key Registry

Die Registry enthält keine privaten Schlüssel:

```sql
CREATE TABLE security.key_versions (
    key_id text NOT NULL,
    key_version integer NOT NULL,
    role text NOT NULL CHECK (role IN ('evidence-signing','audit-anchor-signing','manifest-signing','transport-auth','backup-wrap')),
    algorithm text NOT NULL,
    public_key bytea,
    status text NOT NULL CHECK (status IN ('requested','provisioned','active','retiring','retired','revoked')),
    kms_reference text NOT NULL,
    created_at timestamptz NOT NULL,
    activated_at timestamptz,
    retired_at timestamptz,
    revoked_at timestamptz,
    PRIMARY KEY (key_id, key_version),
    UNIQUE (kms_reference)
);
```

Nur ein Service-Account darf Key-Metadaten anlegen. Der Assurance-Service darf aktive Key-Versionen lesen und Signatur-/Verifikationsoperationen anfordern. Er darf keine Statusänderung selbst durchführen.

### 1.7 Betriebs-Gates für KMS/HSM

Ein produktiver Rollout ist erst freigabefähig, wenn folgende Tests bestanden sind:

- KMS nicht erreichbar: keine neue Annahme signierter Evidenz und kein lokaler Fallback.
- KMS Timeout: begrenzte Wiederholung mit Idempotency-ID, danach `DEGRADED_READ_ONLY`.
- falsche Key-Version: Ablehnung und Audit-Ereignis.
- widerrufener Schlüssel: Quarantäne und Revalidierungsmarkierung.
- Rotation während paralleler Verifikation: alte Artefakte bleiben deterministisch prüfbar.
- KMS-Recovery: keine doppelte Rotation und keine doppelte Auditbuchung.
- KMS-HSM-Audit-Referenz fehlt: Operation nicht als erfolgreich markieren.

## 2. Persistentes Append-only-Audit-Ledger

### 2.1 Ledger-Eigenschaften

Das Ledger ist die autoritative lokale Reihenfolge für Assurance-Entscheidungen. PostgreSQL speichert die operative Kopie. Ein unveränderlicher Anchor Store speichert signierte Segment- oder Checkpoint-Nachweise.

Das Ledger akzeptiert keine UPDATE- oder DELETE-Operationen im Anwendungspfad. Korrekturen werden als neue Ereignisse mit Referenz auf das fehlerhafte Ereignis geschrieben.

### 2.2 Ereignisformat

```json
{
  "schema": "apophis.audit-event/v2",
  "event_id": "evt-uuid",
  "run_id": "run-uuid",
  "tenant_id": "local-synthetic",
  "event_type": "evidence.accepted",
  "actor_id": "assurance-core",
  "purpose": "synthetic-assurance",
  "payload_digest": "sha256:...",
  "occurred_at": "...",
  "observed_at": "...",
  "sequence": 1842,
  "prior_hash": "sha256:...",
  "event_hash": "sha256:...",
  "key_id": "audit-anchor-signing-prod",
  "key_version": 3,
  "signature": "base64...",
  "classification": "synthetic",
  "external_effect": "none"
}
```

`event_hash` bindet alle fachlichen Felder außer `signature`. `prior_hash` bindet die Reihenfolge. `run_id`, `tenant_id`, `purpose` und `payload_digest` verhindern, dass ein korrekt signiertes Ereignis in einen anderen Kontext kopiert wird.

### 2.3 SQL-Modell

```sql
CREATE TABLE audit.ledger_events (
    ledger_seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_id uuid NOT NULL UNIQUE,
    run_id uuid NOT NULL,
    tenant_id text NOT NULL,
    event_type text NOT NULL,
    actor_id text NOT NULL,
    purpose text NOT NULL,
    payload_digest text NOT NULL CHECK (payload_digest ~ '^sha256:[0-9a-f]{64}$'),
    occurred_at timestamptz NOT NULL,
    observed_at timestamptz NOT NULL,
    prior_hash text NOT NULL CHECK (prior_hash ~ '^sha256:[0-9a-f]{64}$|^genesis$'),
    event_hash text NOT NULL UNIQUE CHECK (event_hash ~ '^sha256:[0-9a-f]{64}$'),
    key_id text NOT NULL,
    key_version integer NOT NULL,
    signature bytea NOT NULL,
    event_json jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    external_effect text NOT NULL CHECK (external_effect = 'none')
);

CREATE TABLE audit.ledger_checkpoints (
    checkpoint_seq bigint PRIMARY KEY,
    first_seq bigint NOT NULL,
    last_seq bigint NOT NULL,
    segment_hash text NOT NULL,
    prior_checkpoint_hash text NOT NULL,
    anchor_key_id text NOT NULL,
    anchor_key_version integer NOT NULL,
    anchor_signature bytea NOT NULL,
    anchored_at timestamptz NOT NULL,
    anchor_reference text NOT NULL UNIQUE
);

CREATE TABLE audit.append_requests (
    request_id uuid PRIMARY KEY,
    event_id uuid NOT NULL,
    request_digest text NOT NULL,
    state text NOT NULL CHECK (state IN ('received','committed','rejected')),
    ledger_seq bigint,
    created_at timestamptz NOT NULL DEFAULT now(),
    completed_at timestamptz
);
```

### 2.4 Atomarer Append-Pfad

Der Writer führt jeden Append in einer Transaktion aus:

1. `BEGIN` mit `SERIALIZABLE` oder einer expliziten Advisory-Lock pro Ledger-Stream.
2. `append_requests` über `request_id` idempotent prüfen.
3. Letzten Ledger-Stand für den Stream sperren.
4. Erwarteten `prior_hash` mit dem gespeicherten letzten Hash vergleichen.
5. Event-Schema, Digest, Zeitgrenzen, Key-Status und Signatur prüfen.
6. Eine neue `ledger_events`-Zeile schreiben.
7. `append_requests.state = committed` setzen.
8. `COMMIT`.

Bei Konflikt wird die Transaktion zurückgerollt. Der Client erhält einen kontrollierten `ledger_conflict`-Fehler und muss den aktuellen Zustand neu lesen. Es gibt keinen automatischen Hash-Rewrite.

### 2.5 Segmentierung und Integritätsanker

Der Anchorer erstellt nach einer konfigurierten Anzahl von Events oder einem Zeitfenster ein Segment:

```text
segment_hash = SHA256(
  schema || first_seq || last_seq || first_event_hash || last_event_hash || count
)
```

Der KMS/HSM-Key `audit-anchor-signing` signiert den Segment-Digest. Der Anchor Store nimmt nur ein bereits bestätigtes Segment an. Der Anchor enthält `checkpoint_seq`, Segment-Hash, vorherigen Checkpoint-Hash, Key-ID, Key-Version und Signatur.

Der Anchor Store kann zunächst ein versionierter, object-locked Bucket sein. Die Datenbank bleibt die operative Quelle. Beim Restore müssen Datenbank und Anchor Store gegeneinander geprüft werden:

- DB bis Anchor: fehlende oder geänderte Events führen zu Quarantäne.
- DB nach Anchor: Events bleiben `UNANCHORED` und werden nach erfolgreicher Prüfung neu geankert.
- Anchor-Lücke: System startet maximal read-only.
- widersprüchlicher Anchor: kein automatisches Zusammenführen.

### 2.6 Zugriffskontrolle

| Rolle | Lesen | Append | Checkpoint | Korrektur | Löschen |
|---|---:|---:|---:|---:|---:|
| `assurance-writer` | eigener Status | ja | nein | nein | nein |
| `audit-verifier` | ja | nein | nein | nein | nein |
| `anchor-worker` | ja | nein | ja | nein | nein |
| `incident-reviewer` | ja | nein | nein | neue Korrektur | nein |
| `backup-service` | Snapshot | nein | nein | nein | nein |
| `db-admin` | technisch | nur Migration | nein | nein | nur Break-Glass |

Break-Glass-Zugriffe erzeugen zwingend ein separates Audit-Ereignis. Das Ledger-Owner-Konto besitzt keine Löschberechtigung im normalen Betriebsnetz.

### 2.7 Ledger-Gates

- Duplicate `event_id`: idempotente Rückgabe oder kontrollierte Ablehnung.
- Geänderter `prior_hash`: Append-Konflikt, kein Rewrite.
- Geänderter Event-Body: Signatur-/Hashfehler.
- Wiederholte `request_id`: genau eine Ledger-Zeile.
- Prozessabbruch vor Commit: keine sichtbare Ledger-Zeile.
- Prozessabbruch nach Commit vor Antwort: Retry liefert das ursprüngliche Ergebnis.
- DB-Restore hinter letzten Anchor: `RECOVERY_QUARANTINE`.
- DB-Restore vor unbestätigten Events: unanchored tail wird geprüft und neu verarbeitet.
- fehlende Zugriffskontrolle: Deployment-Gate schlägt fehl.

## 3. Wiederanlauf und Recovery

### 3.1 Zustandsautomat

```text
BOOT
  -> VERIFY_CONFIG
  -> VERIFY_KEY_ACCESS
  -> VERIFY_LEDGER
  -> VERIFY_ANCHORS
  -> REPLAY_JOURNAL
  -> REBUILD_PROJECTIONS
  -> READY

Jeder Fehler in VERIFY_* oder REPLAY_JOURNAL:
  -> DEGRADED_READ_ONLY oder RECOVERY_QUARANTINE
```

`READY` bedeutet nur, dass der konfigurierte synthetische Assurance-Betrieb konsistent gestartet wurde. Es ist keine Freigabe für reale Aktoren.

### 3.2 Dauerhafter Recovery-Journal-Eintrag

Neben dem Audit-Ledger führt der Orchestrator ein kleines Recovery-Journal:

```sql
CREATE TABLE recovery.checkpoints (
    stream_id text PRIMARY KEY,
    last_committed_seq bigint NOT NULL,
    last_event_hash text NOT NULL,
    last_checkpoint_hash text NOT NULL,
    projection_version text NOT NULL,
    state text NOT NULL CHECK (state IN ('committed','replaying','quarantined')),
    updated_at timestamptz NOT NULL DEFAULT now()
);
```

Der Checkpoint wird in derselben Transaktion wie der fachliche Commit aktualisiert. Projektionen dürfen daraus neu aufgebaut werden. Sie sind nicht die autoritative Quelle für Integrität.

### 3.3 Wiederanlaufsequenz

1. Prozess startet ohne Schreibfreigabe.
2. Konfiguration und Schema-Versionen prüfen.
3. KMS/HSM-Verbindung und aktive Key-Versionen prüfen.
4. Datenbankverbindung, Migrationen und Schreibrechte prüfen.
5. Letzten Checkpoint lesen.
6. Ledger ab Genesis oder letztem verifiziertem Checkpoint prüfen.
7. Alle verfügbaren Anchors prüfen.
8. Events nach dem letzten Checkpoint sequenziell replayen.
9. Duplicate-, Nonce-, Sequenz- und Approval-Zustände aus dem Ledger rekonstruieren.
10. Projektionen aus validierten Events neu erzeugen.
11. Recovery-Ereignis append-only protokollieren.
12. Erst nach erfolgreicher Prüfung auf `READY` wechseln.

### 3.4 Datenbankausfall

**Während des Betriebs:**

- Neue vertrauensabhängige Entscheidungen stoppen.
- Eingangsdaten nur in einer begrenzten lokalen Quarantäne puffern.
- Keine unbestätigten Events als akzeptiert ausgeben.
- Wiederholungen mit fester Idempotency-ID durchführen.
- Nach Ablauf der Queue-Grenze `overflow` zählen und neue Eingaben ablehnen.

**Nach Wiederkehr der Datenbank:**

- Verbindung, Schema und Schreibrechte prüfen.
- Letzten bekannten Ledger-Hash mit dem Datenbankstand vergleichen.
- Quarantäne-Events einzeln mit originalem Digest erneut prüfen.
- Nur einmal appendieren.
- Bei Hashkonflikt `RECOVERY_QUARANTINE` statt automatischer Reparatur.

### 3.5 Prozessabbruch

Jeder Request erhält vor der Verarbeitung eine stabile `request_id`. Der Ablauf ist:

```text
received -> validated -> ledger_committed -> projection_applied -> response_sent
```

Ein Neustart darf nur ab `ledger_committed` fortsetzen. `projection_applied` wird idempotent anhand von `event_id` und `projection_version` durchgeführt. Ein Request ohne Ledger-Commit wird neu validiert. Ein Request mit Ledger-Commit wird nicht erneut in das Ledger geschrieben.

### 3.6 Split-Brain und konkurrierende Instanzen

Für den ersten produktiven Schritt wird genau ein aktiver Ledger-Writer zugelassen. Ein Lease in PostgreSQL bindet `writer_id`, Ablaufzeit und Fence-Token. Jeder Append enthält das aktuelle Fence-Token. Nach Lease-Verlust werden Writes abgelehnt.

Eine spätere Multi-Writer-Architektur braucht einen expliziten verteilten Konsens- und Konfliktvertrag. Sie wird nicht durch parallele PostgreSQL-Verbindungen ersetzt.

### 3.7 Backup und Restore

Backups bestehen aus:

- PostgreSQL Base Backup;
- WAL-Archiv;
- verschlüsseltem Recovery-Journal;
- signiertem Ledger-Checkpoint-Manifest;
- Anchor-Store-Objekten;
- Key-Registry-Metadaten ohne private Schlüssel.

KMS/HSM-Schlüssel werden nicht in das Backup geschrieben. Der Restore benötigt Zugriff auf den zuständigen KMS/HSM-Key und eine dokumentierte Freigabe.

Restore-Reihenfolge:

1. isolierte Zielumgebung bereitstellen;
2. Datenbank und WAL wiederherstellen;
3. Schema- und Migrationsversion prüfen;
4. Key Registry und KMS/HSM-Erreichbarkeit prüfen;
5. Anchors laden und gegen den DB-Stand verifizieren;
6. Ledger von Genesis oder Checkpoint replayen;
7. Projektionen neu berechnen;
8. Recovery-Report signieren;
9. Restore-Test durch Owner und Security Reviewer freigeben;
10. erst danach wieder `READY` zulassen.

### 3.8 Recovery-Ziele

Die Werte müssen vor Pilotbeginn als Betriebsparameter festgelegt werden. Der technische Startwert ist:

| Parameter | Startwert | Messung |
|---|---:|---|
| RPO für bestätigte Audit-Events | 0 | letzter Anchor und DB-Commit |
| RPO für unbestätigte Eingänge | 0 akzeptierte / begrenzte Quarantäne | Queue-/Quarantäne-Zähler |
| RTO für read-only Wiederanlauf | 5 Minuten | Boot bis `DEGRADED_READ_ONLY` |
| RTO für vollständigen synthetischen Betrieb | 15 Minuten | Boot bis `READY` |
| maximale Quarantänegröße | konfiguriert, hart begrenzt | Overflow-Ereignis |
| maximale Replay-Dauer | konfiguriert | Recovery-Metrik |

## 4. Umsetzungsreihenfolge

### Phase A — Verträge und Testdoubles

- `KeyService`, `AuditRepository`, `AnchorStore` und `RecoveryCoordinator` als Python- und Go-Verträge definieren.
- In-memory-Implementierungen nur für Unit-Tests behalten.
- Fehlercodes und Zustandsautomaten als Schemas festlegen.
- Idempotency-, Fence- und Checkpoint-Tests schreiben.

**Abnahme:** Kein produktiver Pfad importiert direkt `KeyRing`, eine lokale Datei als Ledger oder einen impliziten Fallback-Key.

### Phase B — Persistentes Ledger

- PostgreSQL-Migrationen für Key Registry, Ledger, Checkpoints und Append Requests hinzufügen.
- Transactional Append mit `SERIALIZABLE` oder Stream-Lock implementieren.
- Read-only-Verifier und Segment-Anchorer implementieren.
- Restore-/Crash-Harness mit absichtlichem Prozessabbruch ergänzen.

**Abnahme:** Append-Replay ist idempotent. Hashkonflikte führen zu Quarantäne. Ein Crash zwischen Commit und Antwort erzeugt keine Doppelzeile.

### Phase C — KMS/HSM-Adapter

- Einen konkreten Provider-Adapter hinter dem `KeyService` implementieren.
- mTLS-Identität und Secret-Verteilung außerhalb des Repositorys konfigurieren.
- Key-Versionen und KMS-Referenzen persistieren.
- Rotation, Widerruf und KMS-Ausfall in CI mit einem lokalen KMS-Testdouble simulieren.

**Abnahme:** Keine private Key-Material-Rückgabe. Jeder Signaturerfolg besitzt Key-Version und KMS-Transaktionsreferenz.

### Phase D — Recovery und Pilot-Gate

- Startup-Verifier in den Dienst integrieren.
- WAL-/Backup-/Anchor-Restore automatisieren.
- Crash-, DB-Ausfall-, KMS-Ausfall- und Split-Brain-Tests ausführen.
- Runbooks und Rollenfreigaben in `ops/SECURITY-OPERATIONS.md` ergänzen.

**Abnahme:** Zwei aufeinanderfolgende Restore-Läufe erzeugen denselben geprüften Ledger-Zustand. Nicht geprüfte Zustände bleiben außerhalb von `READY`.

## 5. Mindestumfang der nächsten Änderung

Der erste Implementierungsschritt sollte klein bleiben:

1. PostgreSQL-Migration für `key_versions`, `ledger_events`, `ledger_checkpoints`, `append_requests` und `recovery.checkpoints`.
2. Python-Interfaces und Testdouble für `KeyService`, `AuditRepository` und `AnchorStore`.
3. Transactional Append mit Idempotency-Test.
4. Startup-Verifier im simulierten Modus.
5. CI-Tests für Crash-vor-Commit, Crash-nach-Commit, Duplicate-Request, Anchor-Lücke und widerrufene Key-Version.

KMS/HSM-Produktionszugriff und reale Backup-Credentials bleiben Konfigurations- und Betriebsarbeit. Sie gehören nicht in Fixtures, Repository-Dateien oder CI-Logs.

## 6. Offene Entscheidungen vor Produktionsintegration

- Welcher KMS/HSM-Provider und welcher zugelassene Signaturalgorithmus wird eingesetzt?
- Ist ein object-locked Anchor Store verfügbar?
- Welche Aufbewahrungsdauer gilt für Audit-Events und widerrufene Key-Versionen?
- Welche RPO-/RTO-Werte werden vertraglich und betrieblich akzeptiert?
- Wer besitzt Break-Glass-Zugriff und wer prüft ihn nachträglich?
- Wird zunächst Single-Writer mit PostgreSQL-Lease betrieben?
- Welche Evidenz darf nach einem Restore den Status `revalidated` erhalten?

Diese Entscheidungen sind Freigabepunkte. Der Code sollte sie als Konfiguration mit sichtbarem `not-configured` oder `not-approved` behandeln und nicht durch Defaults verdecken.
