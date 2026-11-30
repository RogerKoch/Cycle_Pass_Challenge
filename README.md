# PassForm (Alpenpässe-App)

Lokale Web-App (Einzelperson) für Rad-Trainings- und Ernährungsplanung im Hinblick auf die
Passsaison. Projekt-Brief: [CLAUDE.md](CLAUDE.md), Architektur: [docs/architecture.md](docs/architecture.md),
Formeln/Parameter: [docs/data-model.yaml](docs/data-model.yaml).

## Setup

```bash
python -m venv C:\dev\virtualenvs\cycle_pass_challenge
C:\dev\virtualenvs\cycle_pass_challenge\Scripts\pip install -r requirements.txt
```

## Start / Tests

```bash
C:\dev\virtualenvs\cycle_pass_challenge\Scripts\python main.py
```

Heute (Startseite): http://127.0.0.1:5000 (SQLite-DB `alpenpaesse.db` entsteht beim ersten Start).
Ernährungs-Tagebuch (mobil): http://127.0.0.1:5000/ernaehrung/
Tagesplan Training (mobil): http://127.0.0.1:5000/training/

Lebensmittel-Datenbank einmalig (und nach neuer BLV-Version) importieren:

```bash
C:\dev\virtualenvs\cycle_pass_challenge\Scripts\flask --app main.py import-blv data/Schweizer_Nahrwertdatenbank.xlsx
```

Nährwerte: Schweizer Nährwertdatenbank, Bundesamt für Lebensmittelsicherheit und Veterinärwesen (BLV),
[naehrwertdaten.ch](https://naehrwertdaten.ch) · Barcodes: [Open Food Facts](https://openfoodfacts.org) (ODbL).

```bash
C:\dev\virtualenvs\cycle_pass_challenge\Scripts\python -m pytest backend/tests
```

## NEOLYMP-Bilder (nur Server, nicht im Git)

Die Übungsfotos des NEOLYMP-Sets sind © NEOLYMP GmbH, das Repo ist öffentlich. Sie liegen deshalb nur in
`instance/neolymp/` (per `.gitignore` ausgeschlossen) und werden nach dem Login ausgeliefert. Import aus den
Trainingsplan-PDFs (PyMuPDF nur dafür nötig), lokal und auf dem Server je einmal:

```bash
pip install pymupdf
python scripts/import_neolymp_pdf.py "Trainingsplan W 1-3.pdf" "Trainingsplan W 4-5.pdf"
```

Die Bilder sind nicht im DB-Backup; bei Verlust den Import wiederholen. Ohne Bilder zeigt die App Text und Video-Link.

## Betrieb auf dem Server

Läuft unter `https://161.97.157.97/cpc/` hinter Caddy. Setup und Runbook liegen im Repo `server-infra`.
Produktions-Einstieg ist `serve.py` (waitress, `127.0.0.1:8101`). Ohne Login-Konfiguration startet er nicht.

`instance/config.py` (nicht versioniert):

```python
SECRET_KEY = "..."      # python -c "import secrets; print(secrets.token_hex(32))"
PASSWORD_HASH = "..."   # flask --app main.py hash-password
INTERVALS_ICU_API_KEY = "..."  # optional: intervals.icu → Settings → Developer Settings → API Key
```

Lokal ohne `instance/config.py` gibt es keinen Login. Um den Login lokal über HTTP zu testen, zusätzlich
`SESSION_COOKIE_SECURE = False` setzen.

### Zweite Instanz (weitere Person, z. B. Läuferin)

Gleicher Code und gleiche Checkout, aber eigene Daten, eigenes Passwort, eigener Port. Foods und Mahlzeit-Vorlagen
sind zwischen den Instanzen geteilt (`shared_foods.db` im Repo-Root, Schema `shared`); Tagebuch, Check-ins,
Training und Profil bleiben getrennt.

**1. Deployment der neuen Version (einmalig, vor dem Reset)**

```bash
flask --app main.py backup-db                   # sichert alpenpaesse.db und shared_foods.db
git pull                                        # feature/partner-instance gemergt
# Dienst der ersten Instanz neu starten
```

Beim ersten Start entsteht `shared_foods.db`, die vorhandenen Foods und Vorlagen werden mit gleichen IDs hineinkopiert
(`flask --app main.py copy-shared-foods` macht dasselbe von Hand, idempotent). Die alten Tabellen in `alpenpaesse.db`
bleiben als Sicherung stehen. Der Reset unter Profil (`/api/admin/reset`) lässt Foods und Vorlagen stehen.

**2. Instance-Ordner der zweiten Instanz anlegen**

```bash
mkdir -p instance2 backups2
python -c "import secrets; print(secrets.token_hex(32))"      # -> SECRET_KEY
CPC_INSTANCE_DIR=instance2 flask --app main.py hash-password  # -> PASSWORD_HASH
```

`instance2/config.py` (nicht versioniert):

```python
SECRET_KEY = "..."
PASSWORD_HASH = "..."
SESSION_COOKIE_NAME = "cpc2_session"      # sonst überschreiben sich die Cookies beider Instanzen
INTERVALS_ICU_API_KEY = "..."             # ihr eigener Key, siehe unten
```

**3. Zweiten Dienst starten** (Umgebungsvariablen je Instanz)

| Variable | Instanz 1 (Default) | Instanz 2 |
|---|---|---|
| `CPC_PORT` | 8101 | 8102 |
| `CPC_INSTANCE_DIR` | `instance/` | `instance2` |
| `CPC_DB_PATH` | `alpenpaesse.db` | `instance2/alpenpaesse.db` |
| `CPC_BACKUP_DIR` | `backups/` | `backups2` |
| `CPC_SHARED_DB_PATH` | `shared_foods.db` | gleiche Datei (Default, wenn derselbe Checkout) |

```bash
CPC_PORT=8102 CPC_INSTANCE_DIR=instance2 CPC_DB_PATH=instance2/alpenpaesse.db CPC_BACKUP_DIR=backups2 python serve.py
```

Dazu ein zweiter Service-Eintrag und ein zweiter Caddy-Pfad (z. B. `/cpc2/` → `127.0.0.1:8102`, mit
`X-Forwarded-Prefix /cpc2`) im Repo `server-infra`. Das Backup-Cron für die zweite Instanz braucht dieselben
Umgebungsvariablen.

**4. intervals.icu mit ihrem Garmin verbinden**

1. In *ihrem* intervals.icu-Konto: Settings → Connections → Garmin verbinden (Aktivitäten und Wellness).
2. Settings → Developer Settings → API Key erzeugen, in `instance2/config.py` als `INTERVALS_ICU_API_KEY` eintragen.
   Der Athlet ist immer der Key-Inhaber (`0`), es braucht keine ID.
3. Instanz 2 neu starten, dann unter Profil → intervals.icu „Jetzt synchronisieren“. Läufe (`Run`, `TrailRun`,
   `VirtualRun`) zählen als Ausdauer-Training (kcal per MET 9,8 × kg × h), Krafteinheiten als `WeightTraining`.

**5. Erster Start (ihr Konto)**

1. `/cpc2/` öffnen, mit ihrem Passwort anmelden.
2. Profil: Alter, Grösse, Programmstart, **Geschlecht = Frau**, **Ausdauersport = Laufen**, Alltag/Beruf,
   Zielgewicht (ohne Zielgewicht gilt der Männer-Default 16 % Körperfett), Kraft-Fokus, Ruhetag, fehlendes Material.
3. Check-in: Gewicht (Körperfett/Muskelmasse optional, sonst Schätzung).
4. Kraft-Benchmark unter Check-ins; danach wöchentlich Gewicht und Fragebogen, Review alle 2–4 Wochen.
5. Training: kommt aus intervals.icu oder über Training → Tag → „Lauf erfassen“. Es gibt keinen Laufplan.
6. Ernährung: Defizit nur in den Phasen `base` und `build1` (ab Woche 3 nach Programmstart, 16 Wochen).

## Profil (`/profil/`) und Check-ins (`/checkins/`)

| Abschnitt | Zweck |
|---|---|
| Profil | Alter, Grösse, Programmstart (steuert die Trainingsphase) |
| Check-in | Gewicht, Körperfett, Muskelmasse (FFM wird berechnet) |
| FTP-Test | Beste 1-Min-Leistung → FTP = 75 %, optionale manuelle Korrektur |
| Messwerte | Diagnostik-Werte (RMR, FFM, KFA, VT1/VT2 …); bis dahin gelten Schätzwerte |
| Ist-Zufuhr heute | Tagessumme kcal/Makros manuell setzen (wird vom Ernährungs-Tagebuch überschrieben, sobald es Einträge gibt) |
| Heute | Tagesparameter → Phase, Rad-Zonen, kcal-Ziel, Makros, Soll/Ist, Energy Availability |

Ohne FTP-Test zeigt "Heute" statt der Zonen einen Hinweis.

## API

| Methode | Pfad | Zweck |
|---|---|---|
| GET / POST / PUT | `/api/profile` | Profil lesen / anlegen (409 falls vorhanden) / ändern |
| GET / POST | `/api/checkins` | Check-ins listen (neueste zuerst) / erfassen |
| GET | `/api/checkins/latest` | Neuester Check-in |
| POST | `/api/checkins/ftp-tests` | FTP-Test erfassen (`best_1min_power_watts`, optional `test_date`, `manual_correction_pct`) |
| GET | `/api/checkins/ftp-tests` | Alle FTP-Tests, neueste zuerst |
| GET | `/api/checkins/ftp-tests/latest` | Neuester FTP-Test |
| GET | `/api/baseline` | Alle Baseline-Felder (Wert, Quelle `estimated`/`measured`, Zeitpunkt) + abgeleitete Werte |
| PUT | `/api/baseline/<feld>` | Messwert setzen (`{"value": 1800}`), überschreibt die Schätzung |
| PUT | `/api/intake/<YYYY-MM-DD>` | Tagessumme setzen/überschreiben (`kcal`, `protein_g`, `carbs_g`, `fat_g`), idempotent |
| GET | `/api/intake/<YYYY-MM-DD>` | Tagessumme lesen (404 falls keine) |
| GET | `/api/intake?from=&to=` | Tagessummen im Zeitraum |
| GET | `/api/foods?q=&limit=` | Lebensmittel suchen; ohne `q` zuletzt verwendete |
| GET / PATCH | `/api/foods/<id>` | Lebensmittel lesen / Portion setzen (Name+Nährwerte nur bei eigenen) |
| POST | `/api/foods` | Eigenes Lebensmittel (pro 100 g, optional `portion_label`/`portion_g`, `barcode`) |
| GET | `/api/foods/barcode/<ean>` | Lokal, sonst Open Food Facts (Treffer wird gespeichert) |
| GET | `/api/food-log/<YYYY-MM-DD>` | Einträge je Mahlzeit; `totals` = nur gegessen, `planned_totals` = vorgeplant |
| POST | `/api/food-log` | `{date, meal, food_id, grams}` oder Schnelleintrag `{date, meal, label, kcal, protein_g, carbs_g, fat_g}`, optional `status` (`eaten` Standard, `planned` = vorgeplant, zählt nie als Ist) |
| POST | `/api/food-log/<id>/consume` | Geplanten Eintrag als gegessen übernehmen |
| POST | `/api/food-log/consume` | `{date, meal?}` → alle geplanten Einträge des Tages bzw. der Mahlzeit übernehmen |
| PATCH / DELETE | `/api/food-log/<id>` | Menge ändern / Eintrag löschen |
| GET / POST | `/api/meal-templates` | Vorlagen listen / anlegen (`items` oder `from_date` + `meal`) |
| DELETE | `/api/meal-templates/<id>` | Vorlage löschen |
| POST | `/api/meal-templates/<id>/apply` | `{date, meal?, status?}` → Einträge anlegen (gegessen oder geplant) |
| GET | `/api/plan/today` | Ohne Query: aus dem Trainingskalender (inkl. `training`, `meals`, `fueling`, `timing_hints`). Mit Query (alle Pflicht): `cycling_hours`, `cycling_intensity`, `strength_sessions`, `day_type` |
| GET | `/api/plan/<YYYY-MM-DD>` | Ziel eines beliebigen Tages (wie `today` ohne Query); Gewicht = neuester Check-in bis zu diesem Tag, Tage vor Programmstart 422, schreibt nichts |
| GET | `/api/plan/days?from=…&to=…` | Soll (kcal/Makros) und Ist je Tag für den Ernährungs-Kalender, höchstens 62 Tage |
| GET | `/api/calendar/week/<YYYY-MM-DD>` | Woche Mo–So, fehlende Tage werden aus der Standardwoche erzeugt |
| GET | `/api/calendar/month/<YYYY-MM>` | Monat als volle Wochen Mo–So; schreibgeschützt (legt keine Tage an) |
| GET | `/api/calendar/day/<YYYY-MM-DD>` | Tag aufgelöst: Rad (Abschnitte, Watt), Kraft, Mobility, Hinweise, `slot_options`, `reschedule_options` |
| POST | `/api/calendar/swap` | `{date_a, date_b}` gleiche Woche, ab heute; Regelverstoss → 409 |
| PUT | `/api/calendar/day/<YYYY-MM-DD>/plan` | `cycling_slot`, `planned_minutes` (nur Ausdauerfahrten), `strength_session`; Regelverstoss → 409 |
| PATCH | `/api/calendar/day/<YYYY-MM-DD>` | `status` planned/done/modified/skipped, `note`, `actual_minutes`, `actual_intensity`, `actual_strength_done` |
| POST | `/api/calendar/week/<YYYY-MM-DD>/reset` | Heutige/künftige, nicht erledigte Tage auf Standard zurücksetzen |
| POST / DELETE | `/api/calendar/week/<YYYY-MM-DD>/deload` | Erholungswoche ab heute bis Sonntag starten (Rad −40 %) / selbst gestartete beenden; vergangene Woche → 400, bereits aktiv → 409 |
| GET / POST | `/api/signals` | Fragebögen listen / erfassen (`sleep`, `legs`, `hunger`, `back`, `effort` je 0–3, optional `resting_hr`, `date`), Upsert je Datum |
| GET | `/api/review` | Kennzahlen, offene Befunde (Trigger) mit vorgeschlagener Aktion, Anpassungen |
| POST | `/api/review/decisions` | `{key, decision: accepted\|dismissed}`; `accepted` legt die Anpassung ab heute an |
| GET / DELETE | `/api/adjustments[/<id>]` | Anpassungen listen / zurücknehmen |
| GET | `/api/intervals/status` | intervals.icu konfiguriert?, letzter Sync/Fehler, Anzahl Datensätze (Key wird nie ausgegeben) |
| POST | `/api/intervals/sync` | Letzte 14 Tage importieren; `?if_stale=1` nur wenn letzter Sync > 30 min |

Werte: `cycling_intensity` = `leicht_rekom` · `moderat_base` · `zuegig_tempo` · `rennen_intervalle` · `sehr_hart`;
`day_type` = `ruhetag` · `moderater_tag` · `langer_harter_tag`.

## Berechnungslogik

| Thema | Regel |
|---|---|
| BMR | Mifflin-St Jeor (Mann +5, Frau −161 kcal je nach Profil-Geschlecht) |
| Erhaltung | BMR × 1.45 + Rad-kcal (MET-Tabelle, auf aktuelles Gewicht skaliert) + 300 kcal je Krafteinheit |
| Defizit | 350 kcal nur in Phase `base` und `build1`, sonst 0 |
| Phasen | ab Programmstart: phase0 2 Wo → base 8 → build1 8 → build2 5 → peak_taper 5 → passsaison (Längen sind Annahmen, siehe `backend/engine/training_phase.py`) |
| Makros | Protein 2.6 g/kg FFM, Fett 0.95 g/kg, KH 3 / 5 / 7 g/kg je Tagestyp |
| Messwert-Fallback | Messwert vor Schätzwert (`value`, `source`, `updated_at`). Nur Messwerte werden gespeichert, Schätzwerte und abgeleitete Felder (`rmr_ratio`, `target_weight_kg`) werden bei jedem Lesen berechnet. Gemessener RMR ersetzt den Mifflin-St-Jeor-BMR. |
| Ziel-KFA | Schätzung 16 % (≈ 68 kg bei 57 kg FFM), per `PUT /api/baseline/target_bodyfat_pct` überschreibbar |
| Energy Availability | (Ist-Zufuhr heute − Trainingskcal) ÷ FFM, nur für heute |
| Intake | Ernährungs-Tagebuch in der App; jede Änderung schreibt die Tagessumme nach `intake_days` |

## Stand

Vorhanden: Rad-Zonen, Ernährung, Phasenlogik, Messwert-Fallback, Intake-API, Ernährungs-Tagebuch (mobil), Dashboard, Trainingskalender mit Rad-/Kraft-Einheiten und Tagesplan (mobil). Check-in-Review mit Trigger-Regeln und Plan-Anpassungen. Garmin-Daten via intervals.icu (Aktivitäten als Ist, Auto-Check-ins, Ruhe-HF/HRV-Trigger). Fehlt: Pass-Übersicht.
