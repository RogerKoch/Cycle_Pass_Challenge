# Architektur: Alpenpässe-Applikation

## Ziel

Eine Web-Applikation, die aus Start-Parametern (Alter, Gewicht, FTP, Körperfett % etc.)
automatisch Trainings-, Kraft- und Ernährungspläne ableitet, per Check-ins fortlaufend
aktualisiert, und eine Pass-Übersicht (199 Schweizer Alpenpässe) als weitere Komponente
integriert.

## Komponentenübersicht

| Komponente | Zweck | Status |
|---|---|---|
| **Trainings-Engine** | Rad-Zonen (Coggan) aus FTP, phasenabhängige Intervall-Vorgaben | gebaut (`cycling_sessions.py`) |
| **Kraft-Engine** | Phasenabhängige Sätze/Reps/Übungsauswahl | gebaut (`strength_sessions.py`) |
| **Ernährungs-Engine** | kcal/Makros aus Gewicht, Körperfett %, Trainingslast | gebaut |
| **Trainingskalender** | Standardwoche je Phase, Tauschen/Anpassen/Absagen, Kopplungsregeln | gebaut (`week_plan.py`, `/training/`) |
| **Check-in-Modul** | Wöchentliche/periodische Erfassung, Trigger-Regeln für Re-Kalibrierung | gebaut (`checkin_triggers.py`, Review unter `/checkins/`) |
| **Pass-Planung** | 199 Pässe, Ziele, eigene Pässe; Radtage und Termine folgen ([Plan](specs/2027-01-02-paesse-planung-plan.md)) | Passliste gebaut (`data/passes.json`, `/passuebersicht/`) |
| **Frontend/Dashboard** | Anzeige aller abgeleiteten Pläne + Pass-Übersicht | `/` (Heute), `/training/`, `/ernaehrung/`, `/checkins/`, `/profil/`, `/velo/`, `/passuebersicht/` gebaut |

Alle Komponenten teilen sich **eine SQLite-Datenbank**.

## Grundprinzip: Quelle der Wahrheit bleibt unangetastet

Die drei Recherche-Dokumente (Ernährung, Kraft, Ausdauer) werden **unverändert** unter
`docs/research/` abgelegt. Der Code leitet daraus strukturierte Configs ab
(`data-model.yaml` und weitere), ersetzt die Volltexte aber nicht. Bei Unklarheiten
oder Änderungswünschen wird immer auf die Original-Recherche zurückgegriffen, nie auf
eine bereits komprimierte Zwischenstufe.

## Verzeichnisstruktur

```
alpenpaesse-app/
├── docs/
│   ├── architecture.md              ← dieses Dokument
│   ├── data-model.yaml              ← siehe separate Datei
│   └── research/                    ← Original-Volltexte, 1:1 aus den 3 Chats
│       ├── ernaehrungsplan.md
│       ├── kraftplan.md
│       └── trainingsplan_ausdauer.md
│
├── serve.py                        ← Produktions-Einstieg (waitress, ProxyFix)
├── instance/config.py              ← Secrets, nicht versioniert
├── backend/
│   ├── models/                      # SQLAlchemy/DB-Modelle
│   │   ├── user_profile.py
│   │   ├── checkins.py
│   │   ├── ftp_tests.py
│   │   ├── training_days.py         # Trainingskalender, 1 Zeile pro Tag
│   │   ├── wellbeing.py             # wöchentlicher Kurz-Fragebogen
│   │   ├── strength_benchmarks.py   # Kraft-Benchmark-Tests
│   │   ├── day_comments.py          # Freitext-Kommentar pro Tag
│   │   └── plan_adjustments.py      # übernommene Anpassungen + Review-Entscheidungen
│   ├── engine/                      # reine Berechnungslogik, ungekoppelt von Flask
│   │   ├── cycling_zones.py         # Coggan-Zonen aus FTP
│   │   ├── nutrition_calc.py        # BMR, kcal-Ziel, Makros
│   │   ├── training_phase.py        # Phase aus Programmstart + Datum
│   │   ├── cycling_sessions.py      # Rad-Einheiten je Phase/Slot/Woche, Watt aus FTP
│   │   ├── strength_sessions.py     # Übungsbibliothek, Einheiten A/B je Kraftphase, Mobility, Kraft-Fokus
│   │   ├── strength_benchmarks.py   # Stufen je Übung + Meilensteine aus Kraft-Benchmarks
│   │   ├── week_plan.py             # Standardwoche, Kopplungsregeln, Ersatztage
│   │   ├── zwo_export.py            # Rad-Einheit → Zwift-Workout (.zwo)
│   │   ├── checkin_triggers.py      # Trigger-Regeln des Check-in-Reviews
│   │   └── plan_adjustments.py      # Wirkung der Anpassungen (Defizit, Erholungswoche …)
│   ├── integrations/
│   │   ├── blv_import.py            # BLV-Nährwertdatenbank → foods (CLI import-blv)
│   │   ├── sport_products_import.py # Sport-Produkte (engine/sport_products.py) → foods (CLI import-sport-products)
│   │   ├── open_food_facts.py       # Barcode-Lookup
│   │   └── intervals_icu.py         # Garmin-Daten via intervals.icu-API (Aktivitäten, Wellness, Auto-Check-ins, Workout-Push → Zwift)
│   ├── services/                    # Fachabläufe mit DB-Zugriff (zwischen engine/ und api/)
│   │   ├── day_plan.py              # Tagesplan (build_plan): Zonen, kcal-Ziel, Makros, Tagesablauf
│   │   ├── calendar_view.py         # Kalendertag als JSON (Kalender und Tagesplan)
│   │   ├── pass_catalog.py          # Passliste mit Zielen und eigenen Pässen
│   │   ├── baseline.py              # Messwert vor Schätzwert (RMR, FFM, KFA)
│   │   └── training_calendar.py     # Wochen anlegen, Rad-Einheit auflösen, kcal-Parameter, Tests, Workout-Push
│   └── api/                         # Flask-Endpunkte (REST)
│       ├── profile_routes.py
│       ├── checkin_routes.py
│       ├── calendar_routes.py       # Woche/Tag, Tauschen, Anpassen, Rückmeldung
│       ├── pass_routes.py           # Passliste, Ziele, eigene Pässe
│       ├── review_routes.py         # Fragebogen, Review, Anpassungen
│       └── plan_routes.py
│
├── frontend/
│   ├── heute/                       # Startseite Heute
│   ├── profil/                      # Profil, intervals.icu, Startwerte (FTP/Benchmark), Messwerte
│   ├── checkins/                    # Check-in, Fragebogen, Review, FTP-Test, Kraft-Benchmark
│   ├── shared/                      # shared.css (Design-System), nav.js (Navigation), core.js (Helfer für Heute/Training/Essen), ui.js/chart.js/test-forms.js/forms.css (Formular-Seiten, Charts)
│   ├── training/                    # mobil: Tagesplan (Rad/Kraft/Mobility/Ernährung) + Woche
│   ├── ernaehrung/                  # mobil: Ernährungs-Tagebuch
│   └── passuebersicht/              # Passliste: suchen, filtern, Ziele, eigene Pässe
│
├── data/
│   └── passes.json              # 199 Pässe (aus der Excel-Liste erzeugt, Schlüssel bleiben fest)
│
└── alpenpaesse.db                   # SQLite, wird bei erstem Start erzeugt
```

## Kopplungsregeln zwischen den Engines

1. **Phasen-Synchronisation:** Die Kraftphase folgt der Rad-Phase des Tages
   (Phase 0/Base ↔ Phase 1, Build1 ↔ Phase 2, Build2/Peak/Passsaison ↔ Phase 3,
   `strength_sessions.strength_phase_for`). Ab Build 2 nur 1 Krafteinheit (Mo, A/B im Wochenwechsel).
2. **Wochenregeln** (`week_plan.validate_week`, geprüft bei Tausch und Anpassung):
   blockierend sind zwei Schlüsseleinheiten an aufeinanderfolgenden Tagen (≥48 h) und eine Woche
   ohne kompletten Ruhetag (abgesagter Tag zählt als Ruhetag). Kraft am Tag einer Schlüsseleinheit
   ist nur ein Hinweis (≥6 h Abstand, Rad zuerst).
3. **Kalorisches Defizit:** nur aktiv in Base/Build1 (`nutrition_calc.py` schaltet es ab Build2 auf 0).
4. **Tagestyp steuert Makros:** Ruhetag / moderat (Kraft o. ~1 h Rad) / lang-hart (≥2 h o. Intervalle),
   abgeleitet aus der geplanten bzw. zurückgemeldeten Einheit (`derive_day_type`), bestimmt KH-Menge
   und Intra-Workout-Fueling.
   **Tagesablauf-Modus:** Sind im Profil Basis-Tageswerte gesetzt (`base_kcal/protein/carbs/fat`), gelten Regeln 3 und 4
   nicht; `engine/day_timeline.py` baut stattdessen eine Uhrzeit-Timeline (5 Mahlzeiten + Pre/Intra/Post) und das Tagesziel
   = Basis + Sport-Verpflegung, ohne Defizit (Abendblock 18:00 mit Post im Abendessen, sonst 10:00; der Block kommt aus
   `evening_training_days` bzw. dem Tages-Override). `GET /api/nutrition/review`
   (`engine/nutrition_review.py`) vergleicht den Log je Slot. Siehe `docs/research/tagesablauf-sportverpflegung.md`.
   **Abweichung vom Massnahmenplan (bewusst, Research-Datei unverändert):** Die Regel «Morgentraining ab 11:00: Post ersetzt
   das Mittagessen» entfällt. Der Post-Shake ist immer ein eigener Slot, und das Profilfeld `max_meal_kcal` (Standard 800)
   deckelt jede Hauptmahlzeit; der Überschuss wandert anteilig (kcal + Makros) auf spätere, sonst frühere Mahlzeiten.
   Tagessumme und Makros bleiben gleich. Grund: sonst ~1200 kcal in einem Mittagessen nach langem Training.

## Trainingskalender

| Baustein | Umsetzung |
|---|---|
| Speicherung | `training_days`: Slot (`rekom`, `schluessel_1`, `z2_grundlage`, `z2_oder_rekom`, `schluessel_2`, `lang` oder leer), Krafteinheit A/B, Dauer-Override, Status, Ist-Werte, Notiz. Intervalle, Watt und Übungen werden beim Lesen aus Phase und Woche aufgelöst; Übungstausche liegen dauerhaft in `exercise_swaps`, das Material-Profil (`equipment_profile`: Körpergewicht, einfache Bänder, NEOLYMP) bestimmt die Übungsliste |
| Erzeugung | Lazy beim ersten Abruf einer Woche aus der Standardwoche (Mo Kraft A + Rekom · Di Schlüssel 1 · Mi Z2 · Do Kraft B + Rekom · Fr Ruhe · Sa Schlüssel 2 · So lang). Vor dem Programmstart leer |
| Progression | je Phase/Woche nach *Trainingsplan Ausdauer* §3; Build 1 jede 3. Woche Erholungswoche (−40 % Volumen); Peak: 3 Spezifik- + 2 Taper-Wochen |
| Tauschen | ganze Tage (Rad + Kraft) innerhalb einer Woche, ab heute; der Status bleibt beim Datum. So wird eine abgesagte Schlüsseleinheit auf einen Ersatztag verschoben |
| Anpassen | geplanter Tag: andere Einheit der Phase, Dauer nur bei Ausdauerfahrten (Grundlagen-Abschnitte skalieren, Blöcke bleiben), Kraft an/aus/A↔B |
| Rückmeldung | `done` / `modified` (Ist-Minuten, Intensität, Kraft ja/nein) nur heute/vergangen; `skipped` auch im Voraus mit Grund |
| Ernährung | `/api/plan/today` ohne Parameter rechnet mit dem Kalendertag (Ist vor geplant, abgesagt = 0) und liefert Mahlzeitenverteilung (3 + 2 Snacks), Fueling und Timing-Hinweise |

## Check-in-Review (Trigger-Regeln)

Wöchentlich: Check-in (Waage) und Kurz-Fragebogen (Problem-Score 0–3 für Schlaf, Beine, Hunger, Rücken,
Anstrengung bei gleicher Leistung, optional Ruhe-HF). Das Review (`GET /api/review`) wertet die Regeln live aus
und **schlägt nur vor**: Eine Anpassung wirkt erst nach „Übernehmen“ (`plan_adjustments`, Zeitfenster ab heute),
„Verwerfen“ blendet den Befund aus. Befund-Keys enthalten die Datenbasis (z. B. Datum des neuesten
Check-ins), neue Daten erzeugen neue Befunde. „Rückgängig“ löscht die Anpassung, der Befund ist wieder offen.

| Trigger | Bedingung | Vorschlag | Quelle |
|---|---|---|---|
| `weight_loss_too_fast` | 2-Wochen-Trend (Regression, ≥ 7 Tage Spanne) > 0,7 %/Woche | Defizit −100 kcal | Ausdauer „Schwellen“, Garthe 2011 |
| `weight_stagnation` | Defizit aktiv, Trend ≥ 0 über ≥ 14 Tage (≥ 3 Check-ins in 28 Tagen) | Defizit −100 kcal | Ernährung §6 Warnsignale |
| `diet_break_due` | Defizit ≥ 6 Wochen am Stück (ab 10 Wochen Warnung) | Diät-Pause 7 Tage | Ernährung §6 |
| `target_weight_reached` | Gewicht ≤ Zielgewicht (Baseline) | Erhaltung (Defizit 0, offen) | Ernährung §6 |
| `low_energy_availability` | Ø EA der letzten 7 Tage (≥ 3 Tage mit Zufuhr) < 30 kcal/kg FFM | Defizit −100 kcal | Körperwerte (RED-S) |
| `ftp_stagnation` / `ftp_declining` | zwei Retests ohne Anstieg / zweimal gesunken | Erholungswoche / Diät-Pause | Ausdauer „Schwellen“, Körperwerte |
| `ftp_test_missing` | eingeplanter Ramp-Test vorbei, kein Ergebnis | Hinweis | Ausdauer §6 |
| `recovery_warning` | Schlaf ≥ 2, Anstrengung ≥ 2 oder Ruhe-HF ≥ Ø(4) + 5 | Erholungswoche 7 Tage | Ausdauer „Schwellen“ |
| `legs_flat` | Beine ≥ 2 in zwei Fragebögen in Folge | Kraft reduziert 28 Tage (ohne Beinübungen) | Kraft Signal-Monitoring |
| `back_pain` | Rücken ≥ 2 | McGill Big 3 täglich 28 Tage | Kraft Signal-Monitoring |
| `constant_hunger` | Hunger ≥ 2 | Defizit −100 kcal | Ernährung §6 Warnsignale |
| `checkin_due` / `signals_due` | letzter Eintrag > 7 Tage | Hinweis | Projekt-Brief |

Wirkung: Defizit = Phasen-Defizit + Summe der Deltas (≥ 0), Diät-Pause/Erhaltung → 0 (`effective_deficit`).
Erholungswoche = alle Abschnitte ×0,6 bei gleicher Intensität, außer Ramp-Test und regulärer Build-1-Erholungswoche.
FTP-Retests sind fest im Kalender: Samstag in Phase 0 W1, Base W8, Build 1 W6, Build 2 W5 (Slot `ftp_test`).

## Garmin-Daten via intervals.icu

Garmin hat keine Self-Serve-API; intervals.icu bündelt die Garmin-Daten und hat eine REST-API mit persönlichem
Key (`INTERVALS_ICU_API_KEY` in `instance/config.py`, HTTP Basic mit Username `API_KEY`, Athlet `0`).

| Baustein | Umsetzung |
|---|---|
| Sync | `POST /api/intervals/sync` holt die letzten 14 Tage (Aktivitäten + Wellness), Upsert; im Fenster gelöschte Aktivitäten werden entfernt. Lokal entfernte Aktivitäten (`DELETE /api/intervals/activities/<icu_id>`) bleiben per `ignored`-Flag ausgeblendet. Der Sync liest zusätzlich die Rad-FTP aus `GET /athlete/{id}/sport-settings` (`ftp`, Fallback `indoor_ftp`) und legt bei Änderung einen `ftp_tests`-Eintrag mit `source=intervals` an; ein manueller Ramp-Test gilt, bis sich der intervals.icu-Wert ändert. Auto-Sync beim Öffnen von `/training/`, `/profil/` und `/checkins/` (`?if_stale=1`, höchstens alle 30 min) plus Button. Ohne Key ist alles aus |
| Nachimport | `POST /api/intervals/backfill` holt einmalig bis 12 Monate vor dem Sync-Fenster (wiederholbar). Neue Aktivitäten erhalten `history = 1` und zählen nur für Auswertungen (Velo-Dashboard), nicht für Kalender und kcal; bei Sync-Zeilen werden nur die Dashboard-Felder ergänzt. Vom Wellness kommen nur `ctl`/`atl`: keine Check-ins, keine Ruhe-HF/HRV, kein FTP |
| Velo-Seite | `/velo/`: `GET /api/velo/overview?range=program\|12m` und `GET /api/velo/month/<YYYY-MM>` (`engine/velo_metrics.py`, `services/velo_dashboard.py`). Liest nur (`peek_week`), inklusive Nachimport-Fahrten; Fitness, Ermüdung, Entkopplung und W je Schlag kommen von intervals.icu. Verpflegung (`services/ride_fueling.py`): Essprotokoll «während» ÷ `fueling_minutes`, Ziel aus `build_plan`, also gleich wie auf der Essen-Seite. Bei `sport = running` aus der Navigation ausgeblendet |
| Speicher | neue Tabellen `icu_activities`, `icu_wellness`, `integration_state` (keine Spalten an bestehende Tabellen) |
| Trainings-Ist | `imported_training.summarize_day`: Rad = Typen auf `…Ride`, Kraft = `WeightTraining`. Rad-kcal pro Fahrt = kJ (1 kcal/kJ, Ernährungsplan-Caveat „~3,6 kcal/Wh“); ohne Leistungsmesser MET-Tabelle (moderat, aufs Gewicht skaliert). Garmins Kalorienwert wird nicht verwendet (ohne Leistung teils unplausibel tief, z. B. 351 kcal für 3 h). Intensität aus dem Intensity Factor (Coggan-Bänder). Import vor manueller Rückmeldung; heute ersetzt der Import nur bereits importierte Teile |
| Auto-Check-ins | Jeder Wiegetag wird zum Check-in (Quelle „Garmin“), manueller Check-in desselben Tags hat Vorrang. Fehlender KFA → letzter Wert; Muskelmasse → letzter Wert (liefert intervals.icu nicht, fliesst in keine Berechnung ein). Braucht einen ersten manuellen Check-in |
| Erholung | Trigger `recovery_warning_wellness`: Ruhe-HF Ø 3 Tage ≥ Ø 28 Tage davor + 5 bpm oder HRV ≤ −10 % (≥ 14 Basistage) |

## Messwert-Fallback-Pattern (estimated → measured)

Baseline-Werte (RMR, FFM, Körperfett, VT1/VT2, FatMax, MFO, Ernährungsziele) werden mit
`source: estimated | measured` und `updated_at` gespeichert. Bis zum Diagnostik-Termin
gelten Schätzwerte (Mifflin-St Jeor, Garmin-KFA, Ernährungsplan, %HFmax), danach
überschreiben Messwerte sie. Gespeichert werden nur Messwerte; Schätzwerte und abgeleitete
Felder (`rmr_ratio`, `target_weight_kg`, `energy_availability`) werden bei jedem Lesen neu
berechnet. Details und Formeln: `docs/data-model.yaml` → `baseline_values`.

## Ernährungs-Intake (Ist-Werte)

Die Zufuhr wird **in der App selbst** erfasst: mobile Seite `/ernaehrung/` (PWA, nur Manifest,
kein Service Worker), keine externe Tracker-App.

| Baustein | Umsetzung |
|---|---|
| Lebensmittel | Schweizer Nährwertdatenbank (BLV, `data/Schweizer_Nahrwertdatenbank.xlsx`, ~1.250 Einträge), Import per `flask --app main.py import-blv <pfad>` (idempotent, eigene Portionen bleiben) |
| Suche | `LIKE` auf normalisierter Spalte `search_name` (Kleinschreibung, ohne Umlaut-Punkte/Akzente); Rang: ganzes Wort am Anfang → Präfix → Wortanfang → Teiltreffer, dann Nutzungshäufigkeit |
| Barcode (optional) | Scan im Browser (`@zxing/browser`, CDN) oder Ziffern eintippen → Backend fragt Open Food Facts ab und speichert den Treffer als `source = off`. Kamera nur über HTTPS/localhost |
| Einträge | `food_log_entries` mit Nährwert-**Snapshot**; Schnelleinträge ohne Lebensmittel; Mahlzeit-Vorlagen; eigene Portion je Lebensmittel. `status` = `eaten` oder `planned` (vorgeplant): nur gegessene Einträge fliessen in `intake_days`, Soll/Ist, Energy Availability und Review ein |
| Tagessumme | Jede Änderung am Log berechnet `intake_days` des Datums neu (leerer Tag → Datensatz gelöscht). Log-Einträge überschreiben damit einen per `PUT /api/intake` gesetzten Wert. |

Mit den Ist-Werten berechnet `/api/plan/today` Soll/Ist und die Energy Availability für den
aktuellen Tag; die mobile Seite fragt die vier Tagesparameter dafür in einem Mini-Formular ab.

## Daten-Auswirkung bei Änderungen (Deploy)

Lokal wird gegen eine andere DB entwickelt als in Prod. Vor jedem Deploy klären, was eine
Änderung an **bestehenden Prod-Daten** bewirkt. Faustregel: Was live berechnet wird, ist nach
dem Deploy sofort richtig; was gespeichert ist, bleibt auf dem alten Stand.

| Live berechnet (pro Abruf, nichts nachziehen) | Gespeichert (bleibt nach Deploy, wie es ist) |
|---|---|
| Intervalle, Watt, Zonen, Dauer einer Einheit (aus Slot + Phase/Woche, `engine/`) | `training_days`: Slot, Kraft A/B, Status, Dauer-Override, Ist-Werte, Notiz, Trainingsblock |
| Übungen, Sätze/Reps (aus Phase + Material-Profil) | `exercise_swaps`, `set_logs`, `strength_benchmarks`, `ftp_tests` |
| kcal, Makros, Mahlzeitenverteilung, Fueling (`/api/plan/today`) | `user_profile` inkl. Basiswerte (`base_kcal` …) |
| Schätzwerte Baseline (RMR, Zielgewicht, EA) | `checkins`, `baseline_measurements` (Messwerte), `wellbeing_signals` |
| Check-in-Review-Befunde (Trigger-Regeln) | `plan_adjustments`, `review_decisions` |
| | `food_log_entries` (Nährwert-Snapshot), `intake_days` (Summe, nur bei Log-Änderung neu) |
| | `icu_activities`, `icu_wellness` (Import) |

Checkliste je Änderung (steht auch in `.github/pull_request_template.md`):

| | Frage | Wenn ja |
|---|---|---|
| a | Schema: neue Tabelle oder neue Spalte? | Neue Tabelle → `db.create_all()` beim Start. Neue Spalte in bestehender Tabelle → Eintrag in `_ADDED_COLUMNS` (`backend/app.py`), mit Default, falls `NOT NULL`. Umbenennen, Typ ändern, Löschen → **nicht automatisch**: eigenes Migrationsscript |
| b | Gespeicherte, abgeleitete Daten betroffen? (z. B. Slot aus `default_day_plan`, Kraft A/B, Snapshot) | Bestehende Zeilen behalten den alten Wert. Entscheiden: Replan künftiger, unveränderter Tage (Muster `_replan_future_days` in `backend/api/profile_routes.py`: nur `status = planned`, ohne Override/Notiz) oder einmaliges Datenscript, vorher Backup (`flask --app main.py backup-db`) |
| c | Extern: ändert sich, was an intervals.icu geht? | Workouts der nächsten 7 Tage werden nur beim Push aktualisiert: stündlicher Job (`serve.py`) oder sofort per Sync-Button bzw. `POST /api/intervals/sync`. Vor dem Zwift-Training prüfen |

Im PR alle drei Fragen beantworten („nein“ ist eine Antwort). Daten-Schritte aus b/c gehören
in die Deploy-Notiz für `server-infra`.

**Richtung der Daten:** Prod ist die Quelle der Wahrheit. Die DB wird nur Prod → lokal kopiert
(vor Entwicklung oder Analyse), nie lokal → Prod. Während der Entwicklung kommen in Prod neue
Einträge dazu; darum werden Daten-Schritte aus a/b als Code (Spalte, Replan, idempotentes Script)
deployed und **auf der Prod-DB** ausgeführt, nicht als lokal korrigierte DB-Datei hochkopiert.

## Betrieb auf dem Server

Server 161.97.157.97 (Windows), mehrere Projekte unter einer IP. Setup und Runbook liegen im
separaten Repo `server-infra`.

| Baustein | Umsetzung |
|---|---|
| Reverse Proxy | Caddy (Windows-Dienst), Let's-Encrypt-IP-Zertifikat (Profil `shortlived`) |
| Adressierung | `https://161.97.157.97/cpc/`. Caddy entfernt den Pfad und sendet `X-Forwarded-Prefix`; `serve.py` setzt `ProxyFix(x_prefix=1)`. Das Frontend nutzt nur relative URLs. Später auf Subdomains umstellbar, ohne den Code zu ändern. |
| App-Server | `serve.py` → waitress auf `127.0.0.1:8101` (Port über `CPC_PORT`), WinSW-Dienst |
| Login | `backend/auth.py`: ein Passwort (`PASSWORD_HASH`), permanente Session (365 Tage), Cookie `cpc_session` (Secure, HttpOnly, SameSite=Lax). API ohne Session → 401, Seiten → `/login`. Manifest und Icon sind öffentlich. Ohne `PASSWORD_HASH` (lokale Entwicklung) ist kein Login nötig. |
| Secrets | `instance/config.py` (nicht versioniert): `SECRET_KEY`, `PASSWORD_HASH`; Hash per `flask --app main.py hash-password` |

## Offene Punkte (aus Recherche)

- Annahmen der Trigger (Recherche nennt keine Zahl): Defizit-Schritt −100 kcal, Diät-Pause 7 Tage,
  Ruhe-HF +5 bpm über Ø der letzten 4 Einträge, Erholungswoche ×0,6, Kraft-/Core-Anpassung 28 Tage,
  Retest „Mitte Build“ = Build 1 W6 und „vor Peak“ = Ende Build 2 (zusammengelegt)
- Noch ohne Trigger: Kraft-Benchmarks alle 4 Wochen, Mobility-Stagnation, Durability-Check (brauchen Benchmark-Erfassung)
- Wellness-Trigger: Fenster 3 vs. 28 Tage, +5 bpm und HRV −10 % sind Annahmen (Recherche: „kippt mehrtägig“)
- Ob intervals.icu bei der Garmin-Waage auch Körperfett liefert, ist ungeprüft (Fallback: letzter KFA)

- Kraft-Platzierung: Die Kraft-Recherche empfiehlt Kraft am harten Radtag (danach bzw. ≥6 h später),
  die Ausdauer-Recherche und `data-model.yaml` Mo/Do an lockeren Tagen. Umgesetzt ist Mo/Do.
- Progressionsschritte innerhalb der Phasen (z. B. Sweet Spot 3×10 → 3×12 → 2×20) und die Zuordnung
  der Kraftübungen aus Phase 2/3 zu Einheit A/B sind Annahmen; die Recherche nennt nur Start/Ziel
- Geplante Rad-kcal weiter über MET-Stufen (Ist aus kJ, sobald importiert)

- Mehrere User mit eigenen Daten (heute Einzel-Login): bräuchte `user_id` in allen Tabellen
- Baseline-Fallback: %HFmax-Schätzformel für VT1/VT2 (Prozentwerte, HFmax-Quelle) zurückgestellt

- FTP-Baseline erst nach Zwift-Ramp-Test (Anfang Oktober) verfügbar → Zonen bis dahin
  nicht berechenbar, UI muss das abfangen (Platzhalter/Hinweis anzeigen)
- Col du Sanetsch und Männlichen: Zufahrt/Befahrbarkeit noch zu verifizieren, bevor
  sie in Routen-Planung der Pass-Komponente einfliessen

## Tech-Stack

- Backend: Python, Flask
- DB: SQLite
- Frontend: HTML (+ ggf. leichtes JS, kein schweres Framework nötig für v1)
- Betrieb: waitress hinter Caddy (siehe „Betrieb auf dem Server“)
- Datenimport: intervals.icu-API (bündelt Garmin Connect)

## Zweite Instanz (weitere Person)

Gleicher Code, getrennte Daten. Umgebungsvariablen je Instanz: `CPC_INSTANCE_DIR` (eigene `config.py` mit
`SECRET_KEY`, `PASSWORD_HASH`, `SESSION_COOKIE_NAME`, intervals.icu-Key), `CPC_DB_PATH`, `CPC_BACKUP_DIR`, `CPC_PORT`.

| Thema | Umsetzung |
|---|---|
| Geteilte Daten | `foods`, `meal_templates`, `meal_template_items` liegen in `shared_foods.db` (`CPC_SHARED_DB_PATH`, Default im Repo-Root), von jeder Instanz als Schema `shared` angehaengt (`backend/shared_foods.py`). Das Tagebuch bleibt je Instanz |
| Migration | Beim Start kopiert `copy_legacy_tables()` Alt-Daten der Haupt-DB einmalig mit gleichen IDs nach `shared`, sofern dort leer; die alten Tabellen bleiben als Sicherung (manuell loeschbar). CLI: `flask copy-shared-foods` |
| Profil | `sex` (BMR, Koerperfett-Schaetzung) und `sport` (`cycling` / `running`). `running`: keine Rad-Slots, kein FTP, Kraft-Plan ohne Peak/Taper; Laeufe kommen aus intervals.icu oder manuell (Training-Seite, "Lauf erfassen"), kcal per MET 9,8 |
| Reset | `/api/admin/reset` laesst Lebensmittel **und** Mahlzeit-Vorlagen stehen (geteilt) |
