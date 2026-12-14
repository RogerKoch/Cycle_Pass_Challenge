# Analyse-Kopie der Prod-DB lokal
Stand: 2026-12-14 · Stufe: Feature · Status: **zurückgestellt (optional)**, kein Code, kein Serverzugriff erfolgt

## Ziel
Fachliche Auswertungen (Pläne, Ernährung) sollen auf dem Prod-Stand laufen statt auf einer veralteten lokalen DB.

## Warum zurückgestellt
Roger kopiert Prod regelmässig von Hand nach lokal. Ein Script lohnt sich erst, wenn der Handschritt lästig wird.
Bis dahin gilt: vor fachlichen Auswertungen frisch kopieren.
Fest gilt die Regel aus `docs/architecture.md`: DB nur Prod → lokal, nie zurück.

## Optionen
| | Weg | Pro | Contra | Aufwand |
|---|---|---|---|---|
| **A (Empfehlung)** | Script holt das neueste Offsite-Backup mit lokalem rclone, nur Leserechte | kein Serverzugriff, Backup ist konsistent | Stand bis ca. 24 h alt; rclone installieren, einmal OAuth | S |
| A' | Backup von Hand im Browser laden, Script übernimmt Ablage und Prüfung | keine Installation | Handarbeit | S |
| B | scp direkt vom Server | frischer Stand möglich | neuer Zugang auf dem Server nötig | M |
| C | Download-Route in der App | bequem | ganze DB über das Internet abrufbar | abgelehnt |

Details zu Server und Backups stehen im Repo `server-infra`, nicht hier (dieses Repo ist öffentlich).

## Muss (falls A umgesetzt wird)
- `scripts/fetch-prod-db.ps1` ohne Secrets; rclone-Config ausserhalb des Repos, Installation in `claude-toolkit/docs/setup-pc.md` protokollieren.
- Ablage ausserhalb des Repos (Vorschlag `C:\dev\data\cpc-prod-snapshot\<Datum>\`), App-DB und geteilte Foods-DB zusammen.
- Nach dem Holen `PRAGMA integrity_check`, Dateien schreibgeschützt, nur die letzten 3 Kopien behalten (Gesundheitsdaten).
- Auswertung mit `?mode=ro` oder über eine **Arbeitskopie** (`CPC_DB_PATH`, `CPC_SHARED_DB_PATH`). Nie die App auf den Snapshot starten: Sie ergänzt beim Start Spalten und legt Kalendertage an.
- Leeres `CPC_INSTANCE_DIR`, damit kein Push an intervals.icu ausgelöst wird.

## Nicht
- Rückweg lokal → Prod.

## Akzeptanzkriterien
- [ ] Ein Aufruf legt die neueste Kopie ab und meldet Datum, Grösse und Zeilenzahl der Haupttabellen.
- [ ] Das Script kann nichts auf den Server oder in die Backup-Ablage schreiben.
- [ ] Snapshots liegen ausserhalb des Repos und sind schreibgeschützt.

## Offene Fragen
- A oder A'? Ist der Ablageort ok? Reicht ein Stand vom Vortag?
- Bei A prüfen, ob ein Zugang mit reinen Leserechten die Backups sieht.
