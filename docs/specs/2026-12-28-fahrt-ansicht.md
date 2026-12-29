# Fahrt-Ansicht (Velo Etappe 2)
Stand: 2026-12-28 · Stufe: Feature

## Ziel
Jede Fahrt bekommt eine eigene Seite: Was habe ich gemacht, wie nah am Plan, wo auf der Strecke.

## Nutzer & Kontext
Roger, Handy (kurzer Blick) und Desktop (Analyse). Recherche: [dashboard-chart-design.md](../research/dashboard-chart-design.md).

## Muss 2a
- Einstieg: Tag in der Monatsübersicht antippen → «Fahrt ansehen».
- Kennzahlen: Dauer, Load, Watt Ø und gewichtet, Puls Ø, Höhenmeter; Titel mit Datum, drinnen/draussen, geplante Einheit.
- Karte (nur Fahrten mit GPS): Leaflet lokal im Repo (kein CDN), Kacheln von OpenStreetMap mit sichtbarem «© OpenStreetMap-Mitwirkende».
- Höhenprofil unter der Karte; Darüberfahren/Ziehen/Pfeiltasten bewegt den Punkt auf der Strecke.
- Verlauf: Leistung (mit Zielbereich aus dem Plan), Puls, Trittfrequenz als eigene Felder mit gemeinsamer Zeitachse.
- Ausschnitt: ein Regler in einer Zeile (Mini-Kurve, zwei Griffe), am Desktop zusätzlich Bereich im Chart ziehen, Knopf «Ganze Fahrt». Verlauf, Kennzahlen und Strecke folgen.
- Zeit in Zonen (Puls zuerst; ohne Puls Leistung) mit den Bereichen je Zone (bpm bzw. Watt, wie intervals.icu ausgewertet hat), Farben wie auf der Velo-Seite.
- Höhenprofil folgt dem Ausschnitt; die Skalen im Verlauf ignorieren Nullwerte an Start und Ende.

## Muss 2b
- Intervalle: Tabelle je Block mit Soll-Watt (Plan), Ist-Watt, Puls; ohne passenden Plan nur Ist.
- Puls-Drift: Watt und Puls der 1. und 2. Hälfte als Tabelle, nur ohne Intervalle und ab 30 min; ohne die ersten 10 min und ohne Rollen. (Ersetzt das Punktdiagramm: bei ERG-Fahrten ohne Aussage.)

## Daten
- Streams und Intervalle beim ersten Öffnen von intervals.icu holen, verdichtet in einer neuen Tabelle speichern; Knopf «Neu laden».
- Kein Push zu intervals.icu. GPS-Spur liegt damit auch in der App-DB.

## Nicht
Durability, W′, VAM je Anstieg, Verpflegung, Temperatur, Liste aller Fahrten, Vergleich zweier Fahrten, swisstopo.

## Mockup
[2026-12-28-fahrt-ansicht-mockup.html](2026-12-28-fahrt-ansicht-mockup.html): erste Fassung (ganze Seite), darunter die zweite (Karte, Profil, Regler), die vorgeht.

## Akzeptanzkriterien
- [ ] Indoor-Fahrt: keine Karte und kein Höhenprofil, sonst vollständig
- [ ] Fehlende Daten (Strava, kein Puls, kein GPS, kein Key): Hinweis mit Grund statt leerem Feld
- [ ] 375 px ohne seitliches Scrollen; Regler und Profil per Finger und Tastatur bedienbar
- [ ] Ohne Login weder Seite noch Streams abrufbar
- [ ] Kartenkacheln laden trotz Referrer-Policy des Servers; der Service Worker speichert sie nicht
- [ ] Zweites Öffnen derselben Fahrt ruft intervals.icu nicht auf

## Offene Fragen
- Stream-Namen und Intervall-Format mit einer echten Fahrt prüfen.
- OpenStreetMap sieht den geladenen Ausschnitt (ungefähr Strecke und Wohnort): bewusst so gewählt (Roger, 2026-12-28).
