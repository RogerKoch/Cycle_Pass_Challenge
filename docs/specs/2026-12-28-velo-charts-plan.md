# Bauplan Velo-Charts, Etappe 1a

Stand: 2026-12-28 · Spec: [2026-12-28-velo-charts.md](2026-12-28-velo-charts.md) · Branch: `feature/velo-charts-stil`

## Kern

- Neues Gerüst nur für die Velo-Seite: `frontend/velo/charts.js`. `shared/chart.js` bleibt unverändert (nur seine Helfer `chartTicks`, `chartTime`, `chartNum` werden mitbenutzt).
- Die API liefert immer 12 Monate; der Schieber filtert im Browser (kein Nachladen beim Ziehen).
- Keine Bibliothek, kein Schema, keine neuen intervals.icu-Felder.

## Schritte

| # | Schritt | Dateien | Prüfung |
|---|---|---|---|
| 1 | Formwarnung absolut: `form_warning(form)` = `form < -30` | `engine/velo_metrics.py`, `services/velo_dashboard.py`, `frontend/hilfe/inhalt.md` | Test zuerst: −30 warnt nicht, −30,1 warnt |
| 2 | API: `range` entfällt, Antwort immer ab heute−365, neu `program_start`; Fitness-Punkte mit `fatigue` | `services/velo_dashboard.py`, `api/velo_routes.py`, `tests/test_api_velo.py` | Tests: 12 Monate ohne Parameter, Wochen vor Programmstart ohne Soll, `fatigue` vorhanden |
| 3 | Serien-Token `--series-1/2` (hell/dunkel), Zonenfarben als Token | `shared/shared.css` | `validate_palette.js` |
| 4 | Gerüst: Kopf (Titel, ⓘ, Wert), Legende, Achsen mit Abstand, Werte per Maus/Finger/Pfeile/Esc, Linie, Balken, Punkte | `velo/charts.js` (neu), `velo/style.css`, `velo/index.html` | Browser 375 und 1280 px |
| 5 | Fitness und Form: zwei Felder, Zonen, Werte rechts bzw. oben | `velo/charts.js`, `velo/app.js` | Vergleich mit Mockup |
| 6 | Übrige vier Verläufe aufs Gerüst, je ein ⓘ-Text | `velo/app.js`, `velo/index.html` | jeder Chart mit und ohne Daten |
| 7 | Schieber: Mini-Kurve (Fitness), zwei Griffe, Knöpfe; min. 14 Tage; Start 6 Wochen; «Programm» nur ab Programmstart + 14 Tagen | `velo/range.js` (neu), `velo/app.js`, `velo/style.css` | Tastatur, Handy, alle Knöpfe |
| 8 | Browser-Prüfung hell/dunkel mit Beispieldaten (leeres `CPC_INSTANCE_DIR` im Scratchpad, Port 5059); andere Chart-Seite gegenprüfen | — | Akzeptanzkriterien der Spec |
| 9 | Tests, `code-reviewer`, PR | — | alle Tests grün |

## Regeln

| Thema | Festlegung |
|---|---|
| Zeitraum ohne Werte | Hinweis «Keine Werte im Zeitraum» je Chart |
| Kein Wert überhaupt | Grund aus der API wie heute |
| Wochenbalken | ganze Wochen, die den Ausschnitt berühren |
| Werte im Titel | letzter Punkt im Ausschnitt |
| ⓘ-Texte | in `velo/index.html`, 1–3 Zeilen; Link zur Hilfe bleibt |

## Daten-Auswirkung

(a) Kein Schema. (b) Nichts Gespeichertes betroffen, alles wird pro Abruf berechnet. (c) Kein Push.

## Hinweis

Die Warnung bei −30 absolut wird bei Rogers bisheriger Fitness (höchstens 38, Feldprobe 2026-12-26) kaum je auslösen. Die frühere Regel E6 (−30 % der Fitness) war deshalb gewählt worden. Grenze als Konstante, leicht änderbar.
