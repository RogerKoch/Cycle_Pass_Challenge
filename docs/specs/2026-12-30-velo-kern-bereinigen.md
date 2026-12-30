# Velo-Dashboard Etappe 1: Kern bereinigen
Stand: 2026-12-30 · Stufe: Feature · Backlog I2 · Grundlage: [Review](2026-12-30-velo-dashboard-review.md) (Ä1–Ä5), [Recherche](../research/velo-kennzahlen-anbietervergleich.md)

## Ziel
Die bestehenden Charts sollen nichts Falsches nahelegen: Form-Zonen ohne unbelegte Wertung, drinnen und draussen getrennt, ein einziger Wert für den Puls-Drift. Kein neuer Chart, kein Zielbezug.

## Nutzer & Kontext
Roger, Handy und Desktop, Seiten `/velo/` und Fahrt-Seite. Alle Daten sind schon vorhanden; die Leistungskurve kommt weiterhin live von intervals.icu.

## Muss

**Ä1 Form-Zonen neutral**
- Namen: Übergang, Frisch, **Ausgeglichen** (statt Grauzone), **Aufbau** (statt Optimal), **Sehr müde** (statt Hohes Risiko). Grenzen und Farben bleiben.
- Kachel Form zeigt denselben Zonennamen wie der Chart (Roger, 2026-12-30), unter −30 «Sehr müde (Faustregel)». Erklärtext ohne «Passtage».

**Ä2 Drinnen und draussen trennen**
- «Leistung bei festem Puls» und Puls-Drift: je Tag ein Wert für drinnen und einer für draussen, zwei Farben, Legende und Tooltip mit Namen.
- «Leistung bei festem Puls»: Punkte statt Verbindungslinie, dazu je Gruppe eine Trendgerade über den gewählten Zeitraum. Trend erst ab 5 Tagen mit Wert über mindestens 28 Tage (**Annahme**).
- Titel nennt den letzten Wert mit «drinnen» oder «draussen».

**Ä3 Ein Puls-Drift**
- Überall der Wert von intervals.icu (`decoupling`), überall die Regel aus `long_ride_decoupling`: ab 90 min und Intensität unter 76 % (Rogers Entscheid 2026-12-30).
- Kalender-Tagesdetail: Wert nur noch bei Fahrten, die die Regel erfüllen.
- Fahrt-Seite: Karte erscheint genau dann, auch wenn die Fahrt erkannte Intervalle hat. Watt und Puls der beiden Hälften bleiben als Erklärung, mit Hinweis «ohne die ersten 10 Minuten, daher nicht genau derselbe Wert». Ohne Verlaufsdaten nur der Drift-Wert. Die eigene Drift-Rechnung entfällt.
- Überall derselbe Name «Puls-Drift» (statt teils «Entkopplung») und «Richtwert 5 %» statt «Grenze», ohne «gut» und «erhöht».

**Ä4 Leistungskurve mit W/kg**
- Umschalter W / W/kg, Start mit W. Alle sieben Dauern bleiben.
- Gewicht je Zeitraum: letzter Check-in bis zu dessen Ende, für «jetzt» und «davor» getrennt. Fehlt das Gewicht für «jetzt», ist W/kg gesperrt mit Hinweis; fehlt es nur für «davor», entfällt diese Linie.
- Umschalten lädt nicht neu.

**Ä5 Stunden und Zonen in einem Chart**
- Ersetzt «Stunden pro Woche» und «Zeit in Zonen»: Säulen in Stunden, gestapelt nach Zonen, Soll als Strich, Umschalter Puls / Leistung bleibt. Am Handy weiterhin drei Gruppen.
- Stunden ohne Zonendaten (Fahrt ohne Puls oder Leistung, Rückmeldung ohne Aufzeichnung) als graues Stück «ohne Zonen» = gefahrene Stunden minus Zonenstunden, nie negativ.
- Titel: Stunden der letzten Woche, laufende Woche als «diese Woche» benannt und heller. Anteil locker steht unter dem Chart.
- Wochen mit Soll, aber ohne Fahrt, zeigen weiterhin den Soll-Strich.

**Begleitend:** Texte in `frontend/hilfe/inhalt.md` und den ⓘ-Feldern anpassen.

## Nicht (bewusst ausgeschlossen)
- «FTP pro kg» und «Höhenmeter» bleiben unverändert (Etappe 2), ebenso alles hier nicht Genannte, 1:1 wie auf Prod.
- Eigene Drift-Rechnung unabhängig von intervals.icu (I7), Verpflegung (Etappe 3), Ziellinie (Etappe 4).

## Mockup
[2026-12-30-velo-seiten-mockup.html](2026-12-30-velo-seiten-mockup.html): verbindlich nur für die geänderten Charts. Zeigt das Ziel nach allen Etappen, die Fahrt-Seite bleibt einspaltig.

## Akzeptanzkriterien
- [ ] «Optimal», «Hohes Risiko», «Grauzone» und «Entkopplung» kommen in Oberfläche und Hilfe nicht mehr vor
- [ ] Ein Tag mit je einer Fahrt drinnen und draussen liefert zwei getrennte Werte (Test)
- [ ] Trendgerade fehlt bei 4 Werten oder weniger als 28 Tagen Spanne, erscheint bei 5 Werten über 28 Tage
- [ ] Dieselbe lange Fahrt zeigt in Übersicht, Kalender und auf der Fahrt-Seite denselben Drift; eine Fahrt mit 89 min oder 76 % Intensität zeigt ihn nirgends (Test)
- [ ] W/kg rechnet «jetzt» und «davor» mit dem jeweiligen Gewicht; ohne Check-in ist der Umschalter gesperrt (Test für die Gewichtswahl)
- [ ] Farbige und graue Stücke ergeben zusammen die Wochenstunden; sind die Zonenstunden höher, gibt es kein graues Stück
- [ ] Alle Tests grün; Screenshots vorher/nachher am Handy (375 px) und Desktop, hell und dunkel, mit einer DB-Kopie

## Daten-Auswirkung vor Deploy
Schema: keine Änderung. Gespeicherte Ableitungen: keine, alles wird pro Abruf gerechnet. intervals.icu: kein Push. Rückgängig: PR zurücknehmen genügt.

## Offene Fragen
- Trend-Mindestwerte (5 Tage, 28 Tage) nach dem ersten Blick auf echte Daten prüfen.
