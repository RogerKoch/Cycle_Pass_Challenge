# Velo-Charts neu (Backlog I2, Etappen 1a und 1b)

Stand: 2026-12-28 · Stufe: Feature · Grundlage: [Recherche](../research/dashboard-chart-design.md) · Ergänzt [Velo-Dashboard](2026-12-26-velo-dashboard.md)

## Ziel

Die Verläufe auf `/velo/` lesbar und verständlich machen (1a) und um Charts ergänzen, die für die Pässe helfen (1b). Für Roger, Handy (kurzer Blick) und Desktop (Analyse).

## Etappen

| Etappe | Inhalt | PR |
|---|---|---|
| 1a | Bestehende Verläufe im neuen Stil, gemeinsamer Zeitraum-Schieber | eigener |
| 1b | Höhenmeter, Zeit in Zonen, Leistungskurve | eigener, vorher Mockup |
| 2 | Charts je Training | eigene Spec, vorher Mockup |
| 3 | Nach Gebrauch prüfen, was fehlt oder weg kann | — |

## Muss 1a

**Gemeinsames Chart-Gerüst** (Velo-Seite; Regeln in der Recherche)
- Titel mit ⓘ (Kurzerklärung aufklappbar) und aktuellem Wert als Zahl.
- Achsenwerte mit Abstand zum Chart, X-Beschriftung exakt unter ihrem Datum, Schrift ≥ 12 px, Einheit im Titel.
- Legende ab zwei Serien, Ziel-/Grenzlinien mit Name und Zahl.
- Werte per Maus, Finger und Pfeiltasten; Esc schliesst.
- Neue Serienfarben als Token (hell und dunkel); Statusfarben nur für Zustände.

**Fitness und Form** (wie Mockup)
- Oben Fitness (Fläche) und Ermüdung, unten Form mit Zonen: > 20 Übergang, 5 bis 20 Frisch, −10 bis 5 Grauzone, −30 bis −10 Optimal, < −30 Hohes Risiko.
- Werte am Desktop rechts, am Handy oben.

**Übrige Verläufe** (Stunden pro Woche, Leistung bei festem Puls, Entkopplung, FTP pro kg): gleiches Gerüst.

**Zeitraum-Schieber** (Variante A: Ausschnitt auf Mini-Kurve)
- Ein Schieber oben, wirkt auf alle Verläufe; nicht auf Kalender und Kacheln.
- Knöpfe in einer Zeile: Programm, 6 Wo, 3 Mt, 6 Mt, 12 Mt. Start: Programm (ohne 2 Wochen Programm: 6 Wochen). Ersetzt die Umschaltung Programm / 12 Monate.
- Kleinster Ausschnitt 2 Wochen. «Programm» nur ab Programmstart.

**Formwarnung in der Kachel:** Form < −30 (absolut) statt −30 % der Fitness.

**Seitenaufbau:** Kacheln zuoberst (gleich gross, weitere möglich), dann Monatsübersicht über die ganze Breite, Zeitraum, Fitness und Form, übrige Charts als gleich grosse Karten.

## Muss 1b

| Chart | Inhalt | Daten (intervals.icu) |
|---|---|---|
| Höhenmeter | pro Woche, nur draussen, mit Summe im Zeitraum; ohne Werte im Zeitraum eingeklappt (nur Titel) | `total_elevation_gain` |
| Zeit in Zonen | Stunden je Zone und Woche, umschaltbar Puls (Start; ohne Puls Leistung) / Leistung; Handy 3 Gruppen (locker Z1–2, mittel Z3–4, hart ab Z5), ab 700 px 7 Zonen; Farben blau, grün, gelb, orange, rot, gedämpft (nicht grell); Zonengrenzen und -zeiten von intervals.icu | `icu_zone_times`, `icu_hr_zone_times` |
| Leistungskurve | beste Watt 5 s bis 2 h: Schieber-Zeitraum gegen gleich langen davor | `/athlete/0/power-curves` |

**Daten-Auswirkung 1b:** neue Spalten über `_ADDED_COLUMNS`, auch in `DASHBOARD_FIELDS`; auf Prod danach «Historie erneut laden». Kein Push. 1a ändert keine Daten.

## Nicht

- Charts auf anderen Seiten (Check-ins usw.) bleiben unverändert.
- Keine Chart-Bibliothek, kein Zoom, keine zweite Y-Achse.
- Kalender, Fahrt-Ansicht, Durability und Verpflegung.

## Mockup

[2026-12-28-velo-charts-mockup.html](2026-12-28-velo-charts-mockup.html) (nur «Fitness und Form» und Schieber, Beispielwerte). Schieber-Variante B darin ist verworfen.

## Akzeptanzkriterien

- [ ] Bei 375 px kein seitliches Scrollen; keine Achsenbeschriftung überlappt oder klebt am Chart (375 und 1280 px, hell und dunkel).
- [ ] Jeder Chart hat ⓘ mit Erklärung; Werte sind per Maus, Finger und Tastatur erreichbar.
- [ ] Der Schieber ändert alle Verläufe gemeinsam, auch per Tastatur.
- [ ] Ohne Daten zeigt jeder Chart einen Hinweis mit Grund.
- [ ] Die Seiten ausserhalb von `/velo/` sehen aus wie vorher.
- [ ] Kachel und Chart bewerten dieselbe Form gleich (Grenze −30).
- [ ] 1b: Indoor-Fahrten zählen nicht zu den Höhenmetern; ohne FTP, Puls oder Key kommt ein Hinweis statt eines Fehlers.

## Offene Fragen (vor 1b klären)

- Format von `icu_zone_times` und der Power-Curve-Antwort mit echten Daten prüfen.
- Höhenmeter im Winter: nur Indoor, der Chart bleibt dann leer.
