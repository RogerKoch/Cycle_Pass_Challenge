# Indoor-Kürzung langer Ausfahrten
Stand: 2026-12-14 · Stufe: Feature

## Ziel
In den Monaten auf der Rolle plant die App lange Ausfahrten in voller Outdoor-Dauer (3:00–4:00 h). Laut Recherche
(`docs/research/indoor-wintertraining.md`, Quellen Turner/Brodie/CTS) werden lange Indoor-Fahrten um 25 % gekürzt.
Die App soll das automatisch tun, gesteuert über die im Profil angekreuzten Indoor-Monate.

## Nutzer & Kontext
Roger, Zwift-Training von Oktober bis März. Die Workouts gehen über intervals.icu an Zwift. Die Ernährung rechnet die
kcal aus den Abschnitten der Einheit.

## Muss
- **Profil:** neues Feld `indoor_months` (Monate 1–12, gespeichert als CSV wie `evening_training_days`). Default
  `10,11,12,1,2,3`. Spalte per bestehender Migrationsliste in `backend/app.py`. Validierung im Profil-API.
- **Profil-UI:** Fieldset „Indoor-Monate (Rolle/Zwift)“ mit 12 Chips (Jan–Dez) und einem Satz Erklärung, im selben
  Muster wie „Training nach der Arbeit“ (siehe Mockup).
- **Engine (rein, ohne Flask/DB):** `apply_indoor(session)` in `backend/engine/`:
  - gilt, wenn der Monat des Tages in `indoor_months` liegt und die Einheit **≥ 120 min** dauert; der Ramp-Test ist ausgenommen
  - Zieldauer = Dauer × 0,75, auf 5 min gerundet
  - gekürzt werden **nur lockere Abschnitte** (Z1/Z2, Einfahren/Ausfahren), proportional; Intervalle (Tempo,
    Sweet Spot, Schwelle, Bergsimulation, späte Efforts) bleiben in Anzahl, Länge und Lage gleich
  - Titel zeigt die neue Dauer und den Zusatz „(indoor)“, Hinweis: „Outdoor-Vorgabe h:mm“
- **Reihenfolge in `resolve_cycling`:** Phase-Session → Erholungswoche → **Indoor** → manueller Dauer-Override
  (`planned_minutes` gewinnt) → Event-Vorbereitung.
- Gilt für alle Phasen und alle Einheiten-Slots mit ≥ 120 min (Sonntagsfahrt, lange Samstage in Build 2/Peak).
- Die kcal-Ziele und der intervals.icu-Push folgen automatisch der gekürzten Einheit (keine Extra-Logik).
- Tests im Engine- und API-Test-Set.

## Soll (falls Zeit)
- Badge „Indoor −25 %“ auf der Tageskarte (Heute/Training).
- Fueling-Hinweis bei Indoor-Langfahrten: Flüssigkeit 0,8–1,4 l/h (Recherche Punkt 9).

## Nicht (bewusst ausgeschlossen)
- Schalter Indoor/Outdoor pro Tag. Ausnahmen laufen über den bestehenden Dauer-Override.
- kJ-basierte Planung (CTS-Variante).
- Kürzung von Einheiten unter 2 h.
- Änderung des Wochenvolumens in Build 2 (eigener Entscheid, siehe Recherche „Offen“).

## Mockup (nur UI)
[2026-12-14-indoor-kuerzung-mockup.html](2026-12-14-indoor-kuerzung-mockup.html)

## Akzeptanzkriterien
- [ ] Profil speichert und lädt `indoor_months`. Neue Profile haben Okt–März vorausgewählt, ungültige Monate (0, 13) werden mit 400 abgelehnt.
- [ ] So 24.01.2027 (Build 1 W4): „Lange Ausfahrt 2:40 h + 2×20 min Tempo (indoor)“, beide Tempoblöcke weiterhin 20 min.
- [ ] So 20.12.2026 (Base, 3:00 h): wird 2:15 h.
- [ ] Build 2 Samstag (Bergsimulation 3:00 h): wird 2:15 h, der 60-min-Bergblock bleibt.
- [ ] Ein Tag im April (kein Indoor-Monat) bleibt ungekürzt.
- [ ] Sind alle Monate abgewählt, gibt es keine Kürzung.
- [ ] Ramp-Test, Rekom und Einheiten unter 120 min bleiben unverändert. Die Erholungswoche (108 min) wird nicht zusätzlich gekürzt.
- [ ] Ein manueller Dauer-Override am Tag überschreibt die Indoor-Dauer.
- [ ] Das kcal-Ziel des Tages sinkt entsprechend (z. B. 20.12.: Rad-kcal ca. −25 %).
- [ ] `python -m pytest backend/tests` ist grün, der Farbtoken-Test inbegriffen.

## Offene Fragen
- Keine.
