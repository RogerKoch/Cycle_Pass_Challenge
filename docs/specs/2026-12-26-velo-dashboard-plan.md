# Bauplan Velo-Dashboard, Etappe 1

Stand: 2026-12-26 · Spec: [2026-12-26-velo-dashboard.md](2026-12-26-velo-dashboard.md) · Agent `architect`, API nur an der
Doku geprüft, kein Aufruf mit Rogers Key.

## Kern

- Alle Werte kommen aus den Listen für Aktivitäten und Wellness, **keine Streams nötig**.
- Neu: 7 Spalten, Nachimport `POST /api/intervals/backfill`, `GET /api/velo/overview?range=program|12m`,
  `GET /api/velo/month/<YYYY-MM>`, Seite `/velo/`.
- Der Nachimport ist ein eigener Weg neben `sync()`: nur Aktivitäten und `ctl`/`atl`; kein Gewicht, keine Ruhe-HF/HRV,
  kein FTP, keine Check-ins. Zeitraum heute−365 bis heute−15, in 90-Tage-Blöcken holen, in einer Transaktion schreiben.

## Felder (intervals.icu)

| Bedarf | Feld | Offen |
|---|---|---|
| Fitness, Ermüdung | Wellness `ctl`, `atl` (Fallback Activity `icu_ctl`, `icu_atl`) | kommen sie an jedem Tag? |
| Form | `ctl − atl` (kein eigenes Feld gefunden) | gleicher Tag wie bei intervals.icu? |
| Leistung bei Puls | `icu_power_hr_z2 × 135`, ab 20 min `icu_power_hr_z2_mins` | Skalierung |
| Entkopplung | `decoupling` | Einheit |
| Drinnen | Typ `VirtualRide` oder `trainer` | |
| Etappe 2 | `total_elevation_gain`, `icu_zone_times`, Streams `latlng` (Länge in `data2`), `/activity/{id}/power-vs-hr` | |

Strava-Fahrten liefert die API nur als leeren Stub (`_note`, `source`). Der heutige Parser würde ihn als leere Aktivität
speichern; Stubs überspringen und Anzahl loggen.

## Ergebnis Feldprobe (2026-12-26, Roger)

| Befund | Folge |
|---|---|
| 92 Fahrten (`Ride`, `VirtualRide`) seit Frühling 2026, keine Strava-Stubs; 90-Tage-Abrufe gehen | Historie vollständig nutzbar; Stubs trotzdem abfangen |
| `ctl`/`atl` an allen 253 Wellness-Tagen | kein Fallback auf `icu_ctl`/`icu_atl` nötig; Anfang läuft von 0 ein |
| Fitness höchstens 38 | absolute Grenze −30 würde kaum greifen, stützt E6 in Prozent |
| `icu_power_hr_z2` 35/92, 0,77–1,46 | ist W/bpm; mit 20-min-Filter noch weniger Punkte |
| `decoupling` 56/92, −6 bis 15 | Einheit ist Prozent |
| `trainer` 58/92 gefüllt | leer = draussen, ausser Typ `VirtualRide` |
| `total_elevation_gain` 92/92, `icu_zone_times` 58/92 | für Etappe 2 vorhanden |

## Schritte

| Nr. | Inhalt | Dateien | Prüfung |
|---|---|---|---|
| 0 | Feldprobe (Roger) | Wegwerf-Skript | offene Punkte oben, Strava-Anteil, 90-Tage-Abrufe |
| **PR 1** | **Daten** | | |
| 1 | Spalten, Parser, Upserts, Stubs verwerfen | `app.py`, `models/intervals.py`, `engine/imported_training.py`, `integrations/intervals_icu.py` | `test_intervals_icu.py`, `test_schema_upgrade.py` |
| 2 | `backfill()` + Endpunkt unter `_sync_lock` (ohne Key 409, API-Fehler 502) | `intervals_icu.py`, `api/intervals_routes.py` | Check-ins, Trainingstage, FTP-Tests, Tagebuch, `intake_days`, Review unverändert; zweiter Lauf ändert nichts; Fehler hinterlässt keine Teildaten |
| **PR 2** | **Seite** | | |
| 3 | Berechnung | `engine/velo_metrics.py`, `services/velo_dashboard.py` (neu) | `test_velo_metrics.py` |
| 4 | API, je Element Daten oder `reason` | `api/velo_routes.py` (neu), `app.py` | `test_api_velo.py`; nur `peek_week`, `training_days` wächst nicht |
| 5 | Charts: zweite Reihe, nur Punkte, Text der Grenzlinie, Balken mit Soll-Linie | `shared/chart.js`, `forms.css` | Check-in- und FTP-Chart unverändert |
| 6 | Seite, Navigation (Icon Tacho, bei `running` ausgeblendet), Knopf «Historie laden» | `frontend/velo/*` (neu), `shared/nav.js` | `test_shell.py`, `test_auth.py`; Browser 320/375/1200 px, hell/dunkel |
| 7 | Doku | `architecture.md`, `frontend/hilfe/inhalt.md`, Glossar, `STATUS.md` | alle Tests grün |

Service-Worker-Version nicht hochzählen (Netz zuerst). Login-Schutz greift automatisch.

## Regeln (E1, E3, E4 bestätigt; E2, E5, E6 Vorschlag, als Konstanten leicht änderbar)

| | Regel |
|---|---|
| E1 | **Nichts in der Vergangenheit ändert sich.** Neu nachimportierte Fahrten werden markiert (Spalte `icu_activities.history`) und zählen nur im Velo-Bereich; `imported_records` überspringt sie. Bestehende Zeilen: nur neue Felder füllen, nichts löschen oder überschreiben |
| E2 | Referenzpuls = Mitte der Puls-Z2 aus intervals.icu (Feld ungeprüft), sonst 135 bpm |
| E3 | Entkopplung: Fahrten ≥ 90 min mit IF < 76 % (oder ohne IF) |
| E4 | Vergangener Radtag ab Programmstart ohne Fahrt und Rückmeldung = «ausgelassen» |
| E5 | Abgesagte Tage zählen im Wochen-Soll weiter; vor Programmstart kein Soll |
| E6 | Form als Zahl; Warnfarbe unter −30 % der Fitness (Faustregel nach Friel) |

Ergänzung zum Mockup: Zustand «erledigt» für Rückmeldungen ohne Import.

## Daten-Auswirkung

- **a) Schema:** 7 Spalten über `_ADDED_COLUMNS` (`icu_activities`: `trainer`, `decoupling`, `power_hr_z2`,
  `power_hr_z2_mins`, `history` mit Default 0; `icu_wellness`: `ctl`, `atl`).
- **b) Gespeicherte Ableitungen:** nein. Auf Prod einmalig `backup-db`, dann «Historie laden»; kcal und Kalender bleiben (E1).
- **c) intervals.icu:** kein Push.

## ADR-Vorschlag

Kennzahlen (Fitness, Entkopplung, Power/HR) von intervals.icu übernehmen statt selbst aus Streams berechnen:
weniger Code und gleiche Zahlen, dafür abhängig von deren Definition.

## Risiken

- `ctl`/`atl` lückenhaft → nur Punkte an Fahrttagen.
- Hoher Strava-Anteil → lückenhafte Historie, Tage fälschlich «ausgelassen».
- Anderer Leistungsmesser oder Hitze indoor → Sprünge ohne echte Formänderung.
- In intervals.icu gelöschte alte Fahrten bleiben lokal stehen (Folge von E1).
