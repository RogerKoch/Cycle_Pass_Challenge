# Review Velo-Dashboard (Backlog I8)

Stand: 2026-12-30 · Status: Richtung und Seitenaufbau von Roger bestätigt (2026-12-30) · Noch keine Spec, kein Code
Grundlage: [Recherche mit Anbieter-Matrix](../research/velo-kennzahlen-anbietervergleich.md) · Skizzen: [einzelne Charts](2026-12-30-velo-dashboard-review-mockup.html), [ganze Seiten](2026-12-30-velo-seiten-mockup.html) (erfundene Beispielwerte)

Der Bestand stammt aus Code und Specs, nicht aus einer Sichtung mit echten Daten. Aufwand nach Umfang: S = Anzeige oder Rechnung anpassen, M = neue Auswertung samt Chart und Tests, L = neue Datenquelle oder neue Seite.

## Leitsätze

1. **Jeder Chart stützt eine Entscheidung:** weiter so, mehr essen, erholen oder das Defizit anpassen. Reine Analyse bleibt bei intervals.icu.
2. **Allgemeiner Kern, dünne Zielschicht:** Die Kennzahl gilt für jedes Ziel, nur die Ziellinie kommt vom Ziel. Ohne Ziel zeigt der Chart den Verlauf.
3. **Keine Pass-Werte fest in Charts.** Pässe sind ein mögliches Ziel, nicht die Voraussetzung.
4. **Nicht genannte Elemente bleiben 1:1 wie auf Prod** (Roger, 2026-12-30). Die Seiten-Skizze zeigt sie vereinfacht und ist dafür keine Vorlage. Das gilt auch für die Anordnung der Fahrt-Seite: Sie bleibt einspaltig.

## Etappen

| Etappe | Inhalt | Zielbezug | Aufwand |
|---|---|---|---|
| **1 Kern bereinigen** | Ä1–Ä5: Form-Zonen, indoor/outdoor, Puls-Drift, Leistungskurve, Stunden und Zonen zusammen | keiner | M |
| **2 Fortschritt** | N1 W/kg mit Watt- und Gewichtseffekt, N2 Grösster Tag | keiner | M |
| **3 Verpflegung** | N3 Kohlenhydrate pro Stunde; danach N4 Durability-Test (M) | keiner | S–M |
| **4 Ziellinie** | N5 nächstes wichtiges Event im Dashboard | Event | S–M |
| **5 Zielprofile** | N6 sportliches Ziel im Profil, steuert Zusatzcharts | Zielart | L |

Jede Etappe bekommt eine eigene Spec und einen eigenen PR. Etappe 5 erst, wenn ein zweites Ziel ansteht: Sie müsste auch den Trainingsplan steuern und braucht einen Architektur-Entscheid, am besten zusammen mit Multi-User (I7, ADR 0001).

**Stand im Code:** Das Profil kennt nur ein Körperziel (Gewicht oder Körperfett). Die letzte Trainingsphase heisst fest «Passsaison». Events haben Datum, Art, Priorität und erwartete Dauer (`expected_minutes`), aber keine Höhenmeter und keine Arbeit in kJ.

## Bestand: Übersicht `/velo/`

| Chart | Urteil | Grund | Änderung |
|---|---|---|---|
| Kacheln Fitness / Ermüdung / Form | behalten | Schneller Überblick | Ä1: Warnung unter −30 als «Faustregel» kennzeichnen |
| Monatskalender | behalten | Bester Einstieg in einzelne Fahrten | Ä3: Entkopplung im Tagesdetail nur bei geeigneten Fahrten; heute auch bei Intervallen |
| Zeitraum-Schieber | behalten | Gilt für alle Verläufe | – |
| Fitness und Form | **ändern** | Kurve nützlich, Zonennamen «Optimal» / «Hohes Risiko» nicht belegt | Ä1: neutrale Namen, z. B. «Aufbau» / «Sehr müde» |
| Leistung bei festem Puls | **ändern** | Beste Kurve für aeroben Fortschritt, aber indoor und outdoor gemischt | Ä2: getrennt darstellen, Trend statt einzelner Punkte |
| Entkopplung lange Fahrten | **ändern** | Aussagekräftig, gleiches Problem | Ä2; 5 % als «Richtwert» |
| Leistungskurve | **ändern** | Zeigt, bei welcher Dauer man stärker wird; der Bezug zum Gewicht fehlt | Ä4: Umschalter W / W/kg; alle Dauern bleiben, denn welche zählt, hängt vom Ziel ab |
| Stunden pro Woche | **zusammenlegen** | Gleiche Achse wie Zeit in Zonen | Ä5: ein Chart, Zonen gestapelt, Soll als Strich |
| Zeit in Zonen | **zusammenlegen** | wie oben | Ä5; Stunden ohne Zonendaten grau |
| FTP pro kg | **umbauen** | Zeigt nicht, ob Training oder Abnahme gewirkt hat | N1 |
| Höhenmeter pro Woche | **ersetzen** | Indoor ohne Aussage; der einzelne lange Tag sagt mehr als die Wochensumme | N2; Höhenmeter dort als Zusatzangabe |

## Bestand: Fahrt-Seite

| Element | Urteil | Grund |
|---|---|---|
| Kacheln, Karte, Höhenprofil, Verlauf | behalten | Zeigen die Fahrt selbst, nichts Umstrittenes |
| Intervalle Soll/Ist | behalten | Direkter Planbezug |
| Zeit in Zonen | behalten | Kontrolle der einzelnen Einheit |
| Puls-Drift | **ändern** (Ä3) | Eigene Rechnung, Übersicht und Kalender nutzen den Wert von intervals.icu. Für dieselbe Fahrt sind zwei verschiedene Zahlen möglich |
| Verpflegung g KH/h | **neu** (Etappe 3) | Steht direkt beim Puls-Drift derselben Fahrt. Bei zwei Fahrten am Tag gilt der Tageswert, das kennzeichnen (siehe N3) |

## Neue Charts

| Nr. | Chart | Frage | Entscheidung | Etappe | Daten |
|---|---|---|---|---|---|
| N1 | **W/kg im Verlauf**, Veränderung aufgeteilt in Watt und Gewicht | Wirkt das Training oder nur die Waage? | Defizit halten oder pausieren | 2 | gespeichert: FTP-Tests, Gewicht. Zwischen zwei Tests gilt die letzte FTP, das im Chart kennzeichnen |
| N2 | **Grösster Tag** und zwei Tage in Folge je Woche, in Stunden oder kJ | Welche Belastung bin ich gewohnt? | lange Fahrt verlängern oder halten | 2 | gespeichert: Dauer, `joules`, `elevation_gain` |
| N3 | **Verpflegung g KH/h** gegen Ziel | Esse ich unterwegs genug? | mehr mitnehmen | 3 | Essprotokoll «während» ÷ Fahrzeit. Nur pro Tag zuordenbar: bei zwei Fahrten am Tag über beide gerechnet; Fahrten ohne Eintrag als «nicht erfasst», nicht als 0 |
| N4 | **Durability-Test**: 20 min frisch gegen 20 min nach 1000 kJ, alle 6–8 Wochen | Wie viel bleibt nach Stunden? | mehr lange Einheiten oder mehr Intensität | nach 3 | API kennt Kurven nach X kJ (`fatigue=kj0`), mit echten Daten nicht getestet. Test muss in den Trainingsplan |
| N5 | **Ziellinie**: grösster Tag gegen erwartete Dauer des nächsten wichtigen Events | Reicht das fürs Ziel? | Umfang anpassen | 4 | `Event.expected_minutes`. kJ oder Höhenmeter wären neue, freiwillige Felder. Ohne Event oder ohne Dauer keine Linie |
| N6 | **Zusatzcharts je Zielart** | – | – | 5 | Beispiel Berge: Anstiege der Fahrt (Zeit, Hm/h, W/kg, Puls, letzter gegen ersten) und Zeit auf 1000 Hm. Anstiege aus Verlaufsdaten, die nur für geöffnete Fahrten gespeichert sind |

**Rechnung N1:** Watt-Effekt = ΔWatt × Mittel aus 1/kg vorher und nachher; Gewichtseffekt = Mittel der Watt × Δ(1/kg). Die Summe ergibt genau die Veränderung von W/kg.

**Folgen für den Backlog:** N3 und N4 ersetzen die Fassung von I5 (nicht «nach 1500 kJ» aus Alltagsfahrten, nicht «KH gegen Verbrauch»). I6 (Pässe, VAM, Gewichtseffekt auf 1000 Hm) wandert als Zielprofil «Berge» in Etappe 5; der allgemeine Gewichtseffekt kommt mit N1 schon in Etappe 2.

## Bewusst nicht

| Kennzahl | Grund |
|---|---|
| W′bal | Umstritten. Bei einem Ziel mit vielen harten Antritten neu prüfen |
| ACWR, Monotony, Strain | Schwach belegt oder methodisch kritisiert |
| KH-/Fettverbrauch | Schätzung unzuverlässig, intervals.icu hat sie abgeschaltet |
| VO2max-Schätzung | Fürs Velo keine Validierung gefunden, FTP ist direkter |
| Links/Rechts, Quadranten | Führt zu keiner Entscheidung im Plan |

## Entschieden

1. Höhenmeter pro Woche entfallen mit N2 (Roger, 2026-12-30, [Spec Etappe 2](2026-12-30-velo-fortschritt.md)).
