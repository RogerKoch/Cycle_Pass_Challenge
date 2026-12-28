# Velo-Dashboard (Backlog I2)

Stand: 2026-12-26 · Stufe: Feature

## Ziel

Formstand und einzelne Fahrten (Zwift, Garmin) in der App sehen, mit Bezug zum Trainingsplan und mit Werten,
die einfache Dashboards nicht zeigen. Für Roger, am Handy und Desktop.

## Nutzer & Kontext

- Datenquelle ist intervals.icu (bestehende Anbindung, `backend/integrations/intervals_icu.py`), Chart-Vorbild ebenfalls.
- Heute gespeichert: Aktivitäten der letzten 14 Tage ohne Höhe, Zonen, Streams; Wellness ohne Fitness/Ermüdung.

## Muss

Neuer Navigationseintrag **Velo** (am Handy in der Leiste, nicht unter «Mehr»), ausgeblendet bei `sport = running`.

**Nachimport:** einmalig bis zu 12 Monate. Charts starten ab Programmstart, umschaltbar auf 12 Monate.

**Etappe 1 – Übersicht** (Reihenfolge wie im Mockup)

| Element | Inhalt |
|---|---|
| Kacheln | Fitness, Ermüdung, Form (heute) |
| Monatskalender | pro Tag Load; drinnen, draussen, ausgelassen, geplant; Tipp öffnet die Fahrt (ab Etappe 2) |
| Stunden pro Woche | Ist gegen Soll aus dem Plan |
| Fitness und Form | Verlauf |
| Leistung bei festem Puls | Verlauf in Watt |
| Entkopplung lange Fahrten | Verlauf, Grenzlinie 5 % |
| FTP pro kg | Verlauf |

**Etappe 2 – Fahrt-Ansicht**

Eigene Seite pro Fahrt mit allen Zahlen und Diagrammen, erreichbar aus den Tagesdetails im Kalender (Roger, 2026-12-27).
Diagramm-Stil: nach Vorlagen, die Roger noch liefert.

- Kennzahlen: Dauer gegen Plan, Load, gewichtete Leistung, Entkopplung.
- Leistung und Puls über die Zeit, mit Zielbereich aus der geplanten Einheit.
- Zeit in Zonen.
- Leistung gegen Puls je Minute, 1. und 2. Hälfte farbig, Puls um die Verzögerung verschoben.
- Nur draussen: Strecke auf swisstopo-Karte und Höhenmeter.

## Soll (falls Zeit)

- Am Desktop die Übersicht zweispaltig.

## Nicht (bewusst ausgeschlossen)

- Höhenmeter und Karte bei Indoor-Fahrten (virtuelle Welt, keine Aussage).
- Etappe 3 (Durability, Verpflegung gegen Verbrauch): später, Backlog I5.
- Pässe-Tracking inkl. VAM und Gewichtseffekt: eigenes Thema, Backlog I6.

## Mockup

[2026-12-26-velo-dashboard-mockup.html](2026-12-26-velo-dashboard-mockup.html) (Beispielwerte). Übersicht von Roger
freigegeben; die Fahrt-Ansicht war nur als erste Skizze zu sehen.

## Akzeptanzkriterien

- [ ] Nach dem Nachimport sind Check-ins, Trainingstage, FTP-Tests und Ernährungsdaten unverändert.
      Der heutige Sync legt aus Wiegewerten Auto-Check-ins an, das darf beim Nachimport nicht passieren.
- [ ] Alle Elemente der Etappe 1 zeigen bei 375 px ohne seitliches Scrollen Daten oder einen Leerzustand mit Grund.
- [ ] Ohne FTP, ohne Puls, ohne Leistungsmesser oder ohne intervals.icu-Key: Hinweis statt Fehler.
- [ ] Indoor-Fahrten zeigen weder Karte noch Höhenmeter.
- [ ] Eine in intervals.icu gelöschte oder lokal entfernte Aktivität erscheint nicht.
- [ ] Neue Spalten laufen über `_ADDED_COLUMNS`; die Daten-Auswirkung steht im PR.

## Offene Fragen (vor dem Bauen klären)

- An der intervals.icu-API prüfen: Felder für Fitness/Ermüdung, Höhe, Zonenzeiten, Entkopplung; Abruf der Streams inkl. GPS;
  was bei Aktivitäten fehlt, die über Strava kommen.
- «Leistung bei festem Puls»: welcher Puls (Vorschlag: oberes Ende von Z2) und aus welchen Fahrten.
- «Entkopplung lange Fahrten»: ab welcher Dauer (Vorschlag: 90 min).
- Streams pro Fahrt speichern oder bei jedem Öffnen holen.
- Karte: Bibliothek lokal ablegen; swisstopo sieht dabei den angezeigten Kartenausschnitt. Nutzungsbedingungen prüfen.
