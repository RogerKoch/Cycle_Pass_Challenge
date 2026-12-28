# Dashboard- und Chart-Design (Velo-Seite)

Recherchiert: 2026-12-28 · Gültig bis ca.: 2027-12 (Bibliotheks-Versionen vor Einbau neu prüfen) · Für: Velo-Dashboard (Backlog I2), Design-Regeln für alle Charts der App

Kennzeichnung: **belegt [n]** = Quelle gelesen · **Annahme** = eigene Einschätzung oder nicht gelesene Quelle.

## Kurzfassung (entscheidungsrelevant)

1. Die unschöne Achsenbeschriftung ist eine Frage der Gestaltung in `chart.js`, keine fehlende Bibliothek. Ursachen siehe «Ist-Zustand». — Annahme (aus dem Code, nicht am Bildschirm geprüft)
2. Eine Aussage pro Chart, Aktuellwert als Zahl über dem Chart, Achsen zurückhaltend (3–4 Werte am Handy), Einheit im Titel. — Annahme, gestützt auf [8][10]
3. Nie zwei Y-Achsen: Leistung, Puls und Höhe als gestapelte Felder mit gemeinsamer Zeitachse und gemeinsamer Hilfslinie. — Regel aus Skill `dataviz`
4. Die heutigen zwei Serienfarben (`--accent`, `--warn`) fallen durch die Farbprüfung, und `--warn` ist eine Statusfarbe. Eigene Serien-Token einführen. — belegt [V]
5. Linien und Flächen brauchen Kontrast ≥ 3:1 (hell und dunkel), Werte-Kästen müssen schliessbar sein (auch per Tastatur), Zoom-Gesten brauchen Knöpfe als Ersatz. — belegt [5][6][7]
6. Technik: eigenes SVG ausbauen. uPlot (≈ 51 KB) erst, wenn die Fahrt-Ansicht freies Zoomen auf vollen Sekundendaten braucht. — Annahme (Empfehlung), Zahlen belegt [12]
7. Für die Fahrt-Ansicht liefert die intervals.icu-API fast alles fertig (Zonenzeiten, Höhe, W′, Effizienz, Streams). Gespeichert ist davon heute nichts. — belegt [1]
8. Fitness/Ermüdung/Form und alle Grenzwerte sind Faustregeln, keine validierten Schwellen. So beschriften. — belegt [15][16]

## Konsequenzen für das Projekt

| Thema | Folge |
|---|---|
| `chart.js` | Ein Gerüst für alle Charts: Achsen, Titelzeile mit Wert, Legende, Werte-Kasten, Zahlen als Tabelle. Umbau zuerst nur Velo |
| `shared.css` | Neue Token `--series-1` bis `--series-3`, Zonen-Rampe `--zone-1` bis `--zone-7`; Statusfarben nur für Status |
| Daten Übersicht | Neue Spalten für Zonenzeiten, Höhenmeter, Distanz, Effizienz (`_ADDED_COLUMNS`); danach «Historie erneut laden». Sync-Zeilen bekommen beim Nachimport nur `DASHBOARD_FIELDS`, also dort ergänzen |
| Daten Fahrt | Streams pro Fahrt holen; Vorschlag: beim ersten Öffnen holen, verdichtet speichern. Kein intervals.icu-Push nötig |
| Strava | Fahrten aus Strava bleiben leer [1][2] |

## Ist-Zustand Velo-Seite (aus dem Code)

| Befund | Ort |
|---|---|
| Einheit steht frei über der Y-Spalte (`y = 10`) | `chartAxisY` |
| X-Beschriftungen am Rand werden nach innen geschoben und stehen dann neben ihrem Strich | `chartAxisX` |
| Ein Label je 46 px, Schrift 11 px | `chartDateTicks`, `forms.css` |
| Höhe 180–240 px, Breite höchstens 760 px, gleich für Handy und Desktop | `chartBase` |
| Fitness/Form ohne Legende; Farben werden nur im Hinweistext erklärt («Blau Fitness, braun Form») | `velo/app.js` |
| Werte-Kasten nur mit Maus/Finger, nicht per Tastatur oder Esc | `chartHover` |
| Kalender nutzt die Statusfarbe `--ok` für «draussen» (eine Kategorie) | `velo/style.css` |

## Details

### 1. Regeln fürs Design

| # | Regel | Status |
|---|---|---|
| A1 | Balken beginnen bei 0. Linien dürfen einen engeren Bereich zeigen, wenn die Werte an der Achse stehen | Leitlinie [8] |
| A2 | Runde Achsenwerte; Handy 3–4, Desktop 4–6 Gitterlinien (Obergrenze 10) | Obergrenze [8], Rest Annahme |
| A3 | Beschriftung immer waagrecht; bei Platzmangel Labels weglassen, nie drehen | [8][10] |
| A4 | Mindestens 16 px Abstand zwischen X-Labels; Zeitachse 5–10 Labels | [10][11] (nur über Suchtreffer gelesen) |
| A5 | Jahreswechsel und Zeitraum sichtbar; jedes Label steht exakt über seinem Datum | Annahme |
| A6 | Einheit einmal, im Titel oder am obersten Achsenwert; Tausender getrennt, Dezimalkomma | [8], Komma = App-Konvention |
| A7 | Schrift im Chart ≥ 12 px, Ziffern in Achsen tabellarisch | Annahme |
| G1 | Gitter 1 px, durchgezogen, hell; kein Rahmen | [8], `dataviz` |
| G2 | Ziel- und Grenzlinien gestrichelt, mit Name und Zahl; Ziele immer zeigen | [8], `dataviz` |
| L1 | Ab zwei Serien Legende oder Beschriftung am Linienende; höchstens 4 Linien je Feld | [8] |
| L2 | Text nie in Serienfarbe; Farbe nie als einziges Merkmal | [8][9] |
| F1 | Kontrast ≥ 3:1 für bedeutungstragende Linien/Flächen, in beiden Modi prüfen | WCAG 1.4.11 [5] |
| F2 | Farbe folgt der Grösse (Puls immer gleich, Leistung immer gleich), nicht der Reihenfolge | `dataviz` |
| F3 | Zonen als geordnete Rampe mit Z1–Z7-Beschriftung, kein Regenbogen ohne Label | `dataviz` |
| F4 | Grün/Orange/Rot nur für Zustand, nie als Serie | `dataviz` |
| F5 | Dunkelmodus ist eigens gewählt und geprüft, kein automatisches Umkehren | `dataviz` |
| D1 | Handy: Zahl zuerst, Chart darunter, Details auf Antippen. Desktop: zwei Spalten, mehr Kontext | [3][4] |
| D2 | Eine Aussage als Kurzsatz je Chart («Unter 5 % ist gut») | [3], Annahme |

**Farbvorschlag Serien** (mit `validate_palette.js` geprüft [V]):

| Token | Hell (auf `#ffffff`) | Dunkel (auf `#18212d`) | Ergebnis |
|---|---|---|---|
| `--series-1` | `#2a78d6` | `#3987e5` | alle Prüfungen bestanden |
| `--series-2` | `#eb6834` | `#d95926` | alle Prüfungen bestanden |
| heute `--accent` / `--warn` | `#1d4e89` / `#9a5b00` | `#8cbcf5` / `#f0a640` | Helligkeitsband nicht bestanden, dunkel auch Sättigung |

### 2. Verhalten

| Thema | Regel | Status |
|---|---|---|
| Werte zeigen | Senkrechte Hilfslinie rastet auf den nächsten Datenpunkt; ein Kasten mit allen Serien; Wert gross, Name klein | `dataviz` (heute schon fast so) |
| Handy | Antippen und Ziehen; Tipp daneben schliesst. Kasten nicht unter dem Finger (oben im Chart oder feste Zeile darüber) | [10], Annahme |
| Tastatur | Kasten schliessbar mit Esc, bleibt beim Darüberfahren stehen, auch bei Fokus (Pfeiltasten) | WCAG 1.4.13 [6] |
| Trefferfläche | ≥ 24×24 px, wichtige Knöpfe 44 px; dichte Charts: nächster Punkt zählt | [7] |
| Zoom | Übersicht: kein Zoom. Fahrt: Bereich ziehen (Desktop), Abschnitts-Knöpfe und «Zurück» (Handy). Gesten immer mit Knopf-Ersatz | WCAG 2.5.1 [13] |
| Zeitraum | Eine Wahl oben für alles darunter: 6 Wochen · 3 Monate · Programm · 12 Monate. Vor Programmstart automatisch nicht «Programm» | `dataviz`, Annahme |
| Filter | Höchstens drinnen/draussen; erst bei Bedarf | Annahme |
| Nachladen | Alten Stand gedimmt stehen lassen, kein Springen | `dataviz` |
| Barrierefrei | Jeder Chart mit Textbeschreibung; «Zahlen» als Tabelle aufklappbar | WCAG 1.1.1 [9] |

### 3. Chart-Katalog

Daten: **da** = gespeichert · **API** = Feld/Endpunkt laut Spezifikation [1], neu zu holen · **berechnen** = aus Vorhandenem oder Streams.

#### a) Über alle Trainings

| Chart | Aussage | Daten | Verfügbarkeit | Grenzen |
|---|---|---|---|---|
| Fitness, Ermüdung, Form | Baue ich auf, bin ich frisch? | ctl, atl | da | Faustregeln [15][16]; eine Zahl für lange lockere und kurze harte Tage |
| Rampenrate | Steigere ich zu schnell? | `rampRate` oder CTL-Differenz | API / berechnen | Kein belegter Grenzwert |
| Stunden/Load pro Woche gegen Plan | Halte ich den Plan? | moving_seconds, load | da | — |
| Höhenmeter pro Woche (kumuliert Saison) | Bin ich pässetauglich? | `total_elevation_gain` | API | Indoor ausschliessen |
| Intensitätsverteilung pro Woche (Zonen gestapelt) | Trainiere ich genug locker? | `icu_zone_times`, `icu_hr_zone_times` | API | Polarisiert-Studie: 9 Wochen, Labortests [17] |
| Leistungskurve (beste 5 s bis 2 h), 6 Wochen gegen Vorzeitraum | Wo werde ich stärker? | `/athlete/{id}/power-curves` | API | Nur so gut wie die gefahrenen Maximalwerte |
| Puls-Leistungs-Kurve zweier Zeiträume | Weniger Puls bei gleicher Leistung? | `/athlete/{id}/power-hr-curve` | API | Hitze, Koffein, Erholung |
| Effizienz (Watt je Schlag) lockerer Fahrten | Aerobe Fitness | `icu_efficiency_factor` | API (heute Ersatz «Watt bei 135 bpm», da) | Nur mit sich selbst vergleichbar [18] |
| Entkopplung langer Fahrten | Ausdauerbasis | decoupling | da | 5 % bzw. 5–8 % je nach Quelle [18][19] |
| FTP/kg und Gewicht | Passleistung | FtpTest, Check-ins | da | — |
| Ruhepuls, HRV, Schlaf | Erholung | Wellness | da (abhängig von Garmin-Wellness, war am 2026-12-08 inaktiv) | Einzelwerte schwanken, Trend zählen — Annahme |
| Längste Fahrt und grösster Höhenmeter-Tag | Abstand zum Pässetag (3000–4500 Hm) | moving_seconds, Höhe | teils API | — |
| Durability: beste 5/20 min frisch gegen ermüdet | Was bleibt nach 3 Stunden? | Kurven mit Parameter `fatigue` | API | Etappe 3 (I5); Methode beeinflusst das Ergebnis stark [20] |

#### b) Einzelne Fahrt

| Chart | Aussage | Daten | Verfügbarkeit | Grenzen |
|---|---|---|---|---|
| Kopfzahlen gegen Plan | Erfüllt? | Dauer, Load, gewichtete Watt, `icu_variability_index` | da / API | VI bei Bergfahrten höher [21] |
| Leistung, Puls (Höhe, Trittfrequenz) als gestapelte Felder, Zielbereich hinterlegt | Verlauf, Zielzonen getroffen? | Streams + Plan | API | Glättung 30 s nötig — Annahme |
| Zeit in Zonen (Leistung und Puls) | Reiz der Einheit | `icu_zone_times`, `icu_hr_zone_times` | API | — |
| Leistung gegen Puls je Minute, 1./2. Hälfte | Puls-Drift sichtbar | Streams | API + berechnen | Verzögerung des Pulses verschieben |
| Intervalle: Soll gegen Ist je Block | Intervalle sauber? | `/activity/{id}/intervals` | API | Automatische Intervall-Erkennung nicht immer passend — Annahme |
| Puls-Erholung nach Belastung | Erholungsfähigkeit | `icu_hrr` | API | Annahme, keine Quelle gelesen |
| W′-Verbrauch (Reserve über der Schwelle) | Wie oft «ins Rote»? | `w_bal`-Verlauf oder `icu_max_wbal_depletion` | API | Modellwert, nicht gemessen — Annahme |
| Draussen: Karte, Höhenprofil | Wo? | Streams, Karte | API | Nicht für indoor |
| Draussen: VAM und Watt je Anstieg | Kletterleistung | Höhe + Zeit | berechnen | GPS-Höhe ungenau — Annahme; Backlog I6 |
| Draussen: Leistung nach Steigung | Gleichmässig gefahren? | Streams | berechnen | — |
| kJ-Verbrauch und gegessene Kohlenhydrate | Verpflegung gereicht? | joules, `carbs_used`, `carbs_ingested` | da / API (ingested braucht Eingabe) | Ziele siehe `tagesablauf-sportverpflegung.md`; I5 |
| Temperatur gegen Puls | Hitze-Effekt | `average_temp`, Streams | API | Gerätesensor misst oft zu warm — Annahme |
| Trittfrequenz gegen Leistung (Quadranten) | Kraft oder Frequenz? | Streams | berechnen | Für Pässe nur bedingt nützlich — Annahme |

**Empfehlung Etappe 2:** Kopfzahlen, gestapelter Verlauf mit Zielbereich, Zeit in Zonen, Intervalle, Leistung gegen Puls; draussen Höhenprofil und Karte. Rest später.

**Abseits vom Üblichen, lohnend für die Pässe:** Durability, Höhenmeter-Aufbau, Tempo auf 1000 Hm aus W/kg (I6).

### 4. Chart-Technik

| | Eigenes SVG (heute) | uPlot 1.6.32 | Chart.js 4.6.4 + Zoom 3.0.2 | ECharts 6.1.0 | Observable Plot 0.6.19 |
|---|---|---|---|---|---|
| Grösse min. | ~220 Zeilen | 51 KB + 2 KB CSS | 226 + 22 KB | 500 KB (simple) bis 1,1 MB | 212 KB |
| Lizenz | eigen | MIT | MIT | Apache-2.0 | ISC |
| Zeichnet | SVG | Canvas | Canvas | Canvas (SVG-Renderer: Annahme) | SVG |
| Touch | vorhanden (Tippen/Ziehen) | Werte per Finger nicht eingebaut (nur Maus-Ereignisse in den Typen); Pinch nur als Demo | Pan und Pinch im Plugin | nicht geprüft | nicht geprüft |
| Zoom | keiner | ja | Plugin | ja (`dataZoom`) | keiner |
| Gekoppelte Felder | selbst bauen (klein) | eingebaut | nicht geprüft | nicht geprüft | nicht geprüft |
| CSS-Tokens / Dunkel | direkt per CSS | Farben per Funktion lesen, neu zeichnen | per JS lesen (Annahme) | per JS lesen (Annahme) | SVG, teils CSS (Annahme) |
| Barrierefreiheit | selbst | nichts dokumentiert | nicht geprüft | `aria`-Modul | nicht geprüft |

Belege: [12][14]. Gzip-Grössen nennen die gelesenen Primärquellen nicht.

**Empfehlung: eigenes SVG ausbauen.**

- Das Problem sind Gestaltungsentscheide; uPlot vermeidet z. B. keine Label-Kollisionen [14].
- CSS-Token, Dunkelmodus, Touch und Stil-Einheit sind heute schon gelöst.
- Fahrt-Ansicht: Streams auf etwa 1–2 Punkte je Pixel verdichten (Min/Max je Abschnitt behalten); gestapelte Felder teilen Hilfslinie und Zeitfenster. — Annahme, mit echter Fahrt prüfen
- **Umschwenken auf uPlot**, wenn freies Zoomen und Schieben auf Sekundendaten Pflicht wird oder das Zeichnen am Handy spürbar ruckelt. Dann nur für die Zeitreihen der Fahrt; Touch-Handler selbst schreiben [14].
- Karte ist davon unabhängig (eigene Bibliothek, lokal; Entscheid in Etappe 2).

## Offen / von Roger zu prüfen

- Stream-Namen (`watts`, `heartrate`, `cadence`, `altitude`, `latlng`, `w_bal` …): Die Spezifikation listet sie nicht [1]. Mit einer echten Fahrt prüfen (Feld `stream_types`).
- Formwarnung im Code ist relativ («Form < −30 % der Fitness», Kommentar nennt Friel). Die gelesene Friel-Quelle nennt −30 **absolut** [16]. Herkunft der Prozent-Variante klären.
- «Watt bei 135 bpm» rechnet Watt/Schlag × 135, unterstellt also Proportionalität. — Annahme, als Trend lesen.
- Nicht gelesen: Maunder 2021 (Durability), Kritik an Belastungsmodellen (Impellizzeri 2020), W′bal-, VAM-, Puls-Erholungs-Studien, WCAG 1.4.3, Apple-Seite «Charts».
- Trainingswerte sind keine medizinische Beratung.

## Quellen

Alle abgerufen am 2026-12-28.

- [1] intervals.icu API-Spezifikation – https://intervals.icu/api/v1/docs (Feldnamen und Pfade direkt aus dem JSON)
- [2] Forum: API access to Intervals.icu – https://forum.intervals.icu/t/api-access-to-intervals-icu/609
- [3] Apple HIG: Charting data – https://developer.apple.com/design/human-interface-guidelines/charting-data
- [4] NN/g: Dashboards – https://www.nngroup.com/articles/dashboards-preattentive/
- [5] WCAG 1.4.11 – https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html
- [6] WCAG 1.4.13 – https://www.w3.org/WAI/WCAG22/Understanding/content-on-hover-or-focus.html
- [7] WCAG 2.5.8 – https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html
- [8] UK Government Analysis Function: Charts – https://analysisfunction.civilservice.gov.uk/policy-store/data-visualisation-charts/
- [9] WCAG 1.1.1 / 1.4.1, zitiert über [8]
- [10] eBay Playbook: Graphs – https://playbook.ebay.com/design-system/components/graphs (Suchtreffer)
- [11] data.europa.eu: Labels and marks – https://data.europa.eu/apps/data-visualisation-guide/labels-and-marks (Suchtreffer)
- [12] Paketlisten jsDelivr – https://data.jsdelivr.com/v1/packages/npm/uplot@1.6.32 (analog chart.js@4.6.4, chartjs-plugin-zoom@3.0.2, echarts@6.1.0, @observablehq/plot@0.6.19)
- [13] WCAG 2.5.1 – https://www.w3.org/WAI/WCAG22/Understanding/pointer-gestures.html
- [14] uPlot README, Typen, Demo – https://github.com/leeoniya/uPlot · https://unpkg.com/uplot@1.6.32/dist/uPlot.d.ts
- [15] TrainingPeaks: Performance Management Chart – https://www.trainingpeaks.com/learn/articles/what-is-the-performance-management-chart/
- [16] Friel: Training Stress Balance – https://www.trainingpeaks.com/learn/articles/applying-the-numbers-part-3-training-stress-balance/
- [17] Stöggl & Sperlich 2014 – https://www.frontiersin.org/article/10.3389/fphys.2014.00033/abstract
- [18] TrainingPeaks: Metrics Part Two – https://www.trainingpeaks.com/blog/an-introduction-to-more-trainingpeaks-metrics-part-two/
- [19] TrainingPeaks: Glossary – https://www.trainingpeaks.com/learn/articles/glossary-of-trainingpeaks-metrics/
- [20] Hunter, Maunder et al. 2025, Exp Physiol, DOI 10.1113/ep092120 (Abstract)
- [21] wie [18] (Variability Index)
- [V] Eigene Messung: `validate_palette.js` aus Skill `dataviz`
