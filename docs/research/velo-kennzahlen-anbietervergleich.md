# Velo-Kennzahlen: Aussagekraft und Anbieter-Vergleich

Recherchiert: 2026-12-30 · Gültig bis ca.: 2027-12 (Anbieter-Matrix ändert sich schneller als die Studienlage) · Für: Backlog I8, I5, I6 ([Review](../specs/2026-12-30-velo-dashboard-review.md))

Lesart: **belegt [n]** = Quelle nennt es, **Annahme** = eigene Ableitung. Studien wurden auf Abstract-Ebene geprüft (PubMed), nicht im Volltext. Anbieterfunktionen stammen aus deren Seiten, Handbüchern oder Foren, nicht aus eigenen Konten.

## Kurzfassung (entscheidungsrelevant)

1. Fitness/Ermüdung/Form ist eine brauchbare Buchhaltung der Belastung, aber kein Mass für Leistung oder Verletzungsrisiko. Zonennamen wie «Optimal» und «Hohes Risiko» sind nicht gedeckt — belegt [1][2]
2. Für lange Tage zählt, unabhängig vom Ziel, wie viel Leistung nach Stunden noch übrig ist (Durability). Die kritische Leistung sinkt nach 2 h Belastung im Mittel um etwa 10 %, individuell von unter 1 % bis rund 32 % — belegt [3]
3. Durability lässt sich aus normalen Fahrten kaum sauber ablesen: Man fährt spät selten maximal. Ein fester Test (20 min frisch gegen 20 min nach 1000 kJ) ist aussagekräftiger als «beste Werte nach 1500 kJ» — belegt [4][6], die Testform ist eine Annahme
4. Entkopplung hängt mit dem Verlust an Schwellenleistung zusammen (r = −0,76). Die Grenze von 5 % ist eine Trainerregel, kein validierter Wert — belegt [7][8]
5. Verpflegung ist der grösste kurzfristige Hebel: 60 g KH/h verhinderten nach 2 h den Leistungsabfall von 9 % — belegt [9]. Zufuhr gegen Ziel zeigen, nicht gegen geschätzten Verbrauch: intervals.icu hat seine Verbrauchsschätzung im Oktober 2026 abgeschaltet — belegt [11]
6. Am Berg entscheidet Watt pro Kilogramm. 1 kg weniger spart auf 1000 Hm rund 0,7–1,1 min, 10 W mehr rund 2,5–5,5 min — Annahme (eigene Rechnung mit belegtem Modell [12])
7. Indoor und outdoor nicht mischen: bei gleicher Anstrengung 208 W draussen gegen 163 W im Labor — belegt [14]. WKO5 führt Indoor deshalb als eigene Sportart mit eigener FTP [E3]
8. Alle Standardkurven gibt es bei anderen gratis oder im Abo. **Nicht gefunden** habe ich: Bereitschaft für einen Zieltag aus eigenen Tagen (Stunden, kJ, Hm, zwei Tage in Folge), W/kg oder Kletterzeit aufgeteilt in Gewichts- und Watt-Effekt, protokollierte KH/h zusammen mit dem Puls-Drift derselben Fahrt.
9. Rad, Kraft und Ernährung in einer App ist kein Alleinstellungsmerkmal: CoachCat wirbt damit — belegt [H5]. Eigen ist eher, dass Befunde aus einem Bereich einen Vorschlag im anderen auslösen (z. B. FTP sinkt → Defizit pausieren) — Annahme, siehe Abschnitt 4

## Konsequenzen für das Projekt

- Grundsatz (Roger, 2026-12-30): Auswertungen allgemein oder auf das Trainingsziel bezogen, nicht fest auf Pässe. Die Kennzahl ist allgemein, nur die Ziellinie kommt vom Ziel.
- Neu mit dem besten Verhältnis von Nutzen zu Aufwand: W/kg mit Watt- und Gewichtseffekt, grösster Tag (Ziellinie aus dem nächsten Event), Verpflegung je Stunde. Die Grunddaten dafür sind gespeichert. Passtag-Bereitschaft und Zeit auf 1000 Hm sind die Ausprägung für das Ziel «Berge».
- I5 anpassen: Test statt Bestwerte aus normalen Fahrten; KH-Zufuhr gegen Ziel statt gegen Verbrauch.
- I6: VAM je Anstieg erst ab etwa 4–5 % Steigung und nur outdoor anzeigen; Gewichtseffekt als eigene Kennzahl.
- Form-Zonen neutral benennen, 5 % Entkopplung als «Richtwert» beschriften.
- Trendkurven mit Puls (Leistung bei festem Puls, Entkopplung) nach indoor/outdoor trennen.
- Nicht bauen: W′bal, ACWR, Monotony/Strain, KH-Verbrauch, eigene VO2max-Schätzung.

## Details

### 1. Kennzahlen: Frage, Rechnung, Daten, Beleg, Nutzen

Nutzen = für Rogers Ziel (lange Anstiege, Mehrfachpass-Tage, Gewichtsabnahme, 6–8 h/Woche); Einstufung ist eine **Annahme**. Für andere Ziele verschiebt sie sich: VAM, Zeit auf 1000 Hm und Höhenlage zählen nur am Berg, kurze Dauern der Leistungskurve und W′bal eher bei Zielen mit harten Antritten.

| Kennzahl | Frage | Rechnung | Daten | Beleg und Grenzen | Nutzen |
|---|---|---|---|---|---|
| Fitness / Ermüdung / Form (CTL/ATL/TSB) | Wie viel habe ich zuletzt trainiert? | Exponentielles Mittel des Loads, 42 und 7 Tage; Form = Differenz | Load, FTP | Mittel. TSS und Leistungsänderung r ≈ 0,75–0,79, aber nur 15 Personen über 10 Wochen [1]. Load-Daten eignen sich nicht belegt zur Verletzungsprävention [2]. Zonen sind Konvention: TrainingPeaks nennt −29 bis −11 «Optimal» und ab −30 «Overloading», ohne Beleg [D6] | mittel |
| ACWR, Monotony, Strain | Steigere ich zu schnell / zu eintönig? | 7 zu 28 Tage; Mittel ÷ Streuung | Load | **Schwach bis umstritten.** ACWR methodisch kritisiert [15]; Monotony aus einer Beobachtung mit 25 Personen [16] | gering |
| Stunden, Soll/Ist | Halte ich den Plan ein? | Summe je Woche | Dauer | Reine Beschreibung, keine Störgrösse | hoch |
| Zeit in Zonen | Stimmt die Mischung? | Minuten je Zone | Watt oder Puls, korrekte Zonen | Mittel. Polarisiert und pyramidal insgesamt gleich gut; Freizeitsportler profitieren tendenziell eher von pyramidal [17]. Falsche FTP verschiebt alles | mittel |
| Leistungskurve | Wo bin ich stärker geworden? | Bestwerte je Dauer | Watt | Gut als Messwert, aber nur so gut wie die maximalen Versuche. 5/15 s für Pässe kaum relevant (Annahme) | hoch bei 5–60 min |
| W/kg | Wie schnell bin ich am Berg? | Watt ÷ Gewicht | Watt, Gewicht | Gut. Bergzeit skaliert annähernd mit Leistung ÷ Masse [13] | hoch |
| FTP | Wo liegt die Schwelle? | 20 min × 0,95 oder Rampe | Test | Gut wiederholbar (±3 W), aber 12 ± 7 W Abweichung zum maximalen Laktat-Steady-State (n = 11) [18]. Änderungen unter etwa 5 W nicht deuten (Annahme) | hoch |
| Entkopplung (Pw:HR) | Hält der Motor lange durch? | Watt/Puls 1. gegen 2. Hälfte | Watt, Puls | Mittel. r = −0,76 mit dem Verlust an VT1-Leistung [7]; Hitze, Koffein, Trinken und Intervalle stören. 5 % ist Trainerregel [8] | hoch bei langen gleichmässigen Fahrten |
| Leistung bei festem Puls / Effizienz (EF) | Werde ich aerob besser? | Watt bei Referenzpuls | Watt, Puls | Mittel. Submaximale Tests sind zur Überwachung brauchbar [19]; für EF selbst keine direkte Validierung gefunden. Umgebung und Tagesform streuen | hoch |
| Durability | Wie viel bleibt nach Stunden? | Bestleistung nach X kJ gegen frisch | Watt, maximale Versuche | Phänomen gut belegt [3][4][5], Messung aus Alltagsfahrten schwach [6]. kJ allein genügt nicht, die Intensität zählt mit [5] | sehr hoch, aber nur per Test |
| KH pro Stunde | Esse ich genug? | g ÷ Fahrzeit | Protokoll | Gut für die Wirkung [9][10], kleine Gruppen. Abhängig von ehrlicher Erfassung | sehr hoch |
| KH-/Fettverbrauch | Was habe ich verbrannt? | Modell aus Watt | Watt, FTP | **Schwach.** intervals.icu hat die Berechnung abgeschaltet, weil sie bei zu vielen nicht passt [11] | gering |
| VAM | Wie schnell steige ich? | Höhenmeter ÷ Stunde | GPS/Höhe | Mittel. Nur bei ähnlicher Steigung vergleichbar, unter etwa 4–5 % ungenau, Wind und Höhe fehlen [20] | hoch |
| Zeit auf 1000 Hm | Was bringt 1 kg, was bringen 10 W? | Physikmodell | Watt, Gewicht | Modell gut (R² 0,97; Standardfehler 2,7 W) [12]; Annahmen zu Rad, Rollwiderstand, Steigung | sehr hoch |
| Höhenmeter | Bin ich an Bergtage gewöhnt? | Summe | Höhe | Kein Beleg als Prädiktor gefunden. Indoor nicht nutzbar | mittel, je Tag statt je Woche |
| Arbeit pro Tag (kJ) | Wie nahe bin ich am Passtag? | Σ Watt × Zeit | Watt | Physikalisch exakt, indoor wie outdoor gleich. Zielwert ist eine Annahme | sehr hoch |
| Höhenlage | Warum weniger Watt oben? | Mittlere Höhe je Anstieg | Höhe | Richtung belegt, dosisabhängig [21]; ein Rechner nutzt etwa −12 % auf 2000 m für nicht Akklimatisierte [22]. Individuell verschieden | mittel als Kontext |
| W′bal | Wie viel Spielraum über Schwelle? | CP/W′-Modell | CP, W′ | **Umstritten**, Erholungskonstante individuell [23] | gering, Pässe werden unter Schwelle gefahren |
| HRV, Ruhepuls | Bin ich erholt? | Nachtmessung | Uhr | Schwach bis mittel. HRV-gesteuertes Training: kleiner, nicht signifikanter Effekt (SMD 0,20; −0,09 bis 0,48) [24] | gering bis mittel |
| Befinden, RPE | Wie fühle ich mich? | Fragebogen | Eingabe | Gut. Reagiert empfindlicher auf Belastung als objektive Marker (56 Studien) [25] | hoch, in der App vorhanden |
| VO2max-Schätzung | Wie fit bin ich allgemein? | Herstellermodell | Uhr | Schwach fürs Velo: gefundene Validierungen betreffen Laufen (rund 5–7 % Fehler) [26] | gering |

**Durability im Detail.** 14 Amateure verloren nach 1000 kJ über 20 min 6,5 % (erfolgreichere) gegen 12,5 % (weniger erfolgreiche), bei 5 min gab es keinen Unterschied [4]. Eine Übersicht über 21 Studien nennt 10–20 % Verlust nach 2,5–15 kJ/kg intensiver Arbeit, weniger nach lockerer [5]. Eine Forenauswertung (1350 Anstiege, 33 Amateure, nicht begutachtet) findet im Feld nur 3–5 % und warnt, dass freiwillige Anstiege bloss eine Untergrenze der Leistungsfähigkeit zeigen [6]. Für Roger sind 1000 kJ rund 14 kJ/kg.

**Verpflegung im Detail.** Nach 2 h fiel die Endleistung ohne KH von 260 auf 236 W, mit 60 g/h blieb sie bei 254 W [9]. Nach 3 h: frisch 277 W, Wasser 236 W, 60 g/h 257 W, 120 g/h 266 W (n = 16) [10]. Zielwerte der App stehen in [tagesablauf-sportverpflegung.md](tagesablauf-sportverpflegung.md) und bleiben massgebend.

**Zeit auf 1000 Hm (eigene Rechnung).** Minuten bei 8 % Steigung, 11 kg Rad und Kleidung, Wirkungsgrad 0,97, Crr 0,005, CdA 0,35, Luftdichte 1,1; ohne Höheneffekt.

| Watt am Berg | 74 kg | 71 kg | 68 kg |
|---|---|---|---|
| 160 | 96,4 | 93,1 | 89,8 |
| 180 | 85,9 | 83,0 | 80,2 |
| 200 | 77,6 | 75,0 | 72,5 |
| 220 | 70,8 | 68,5 | 66,2 |
| 240 | 65,2 | 63,1 | 61,0 |

Kletterarbeit: rund 900 kJ pro 1000 Hm. Ein Passtag mit 3000–4500 Hm verlangt also etwa 2700–4050 kJ allein bergauf (**Annahme**, ohne Flachstücke).

### 2. Anbieter-Matrix

Stand 2026-12-30. **ja** / **teilweise** / **nein** (nur wenn eine Quelle es zeigt) / **unklar** (nichts oder nichts Eindeutiges gefunden). «Abo» = kostenpflichtige Stufe. Buchstaben = Anbieterquellen unten.

| Kennzahl | intervals.icu (gratis) | Garmin Connect | Strava | TrainingPeaks | WKO5 (169 $) | Zwift | GoldenCheetah (gratis) |
|---|---|---|---|---|---|---|---|
| Fitness / Form | ja [A1] | teilweise: Trainingsstatus, eigene Logik [B1] | ja, Abo [C1] | ja, Premium [D1] | unklar | teilweise: Score 42 T, Status ohne Formzahl [F1] | ja [G1] |
| Stunden, Umfang | ja [A1] | ja [B2] | teilweise: Log und Monatsvergleich im Abo [C2] | ja [D1] | unklar | ja [F1] | ja [G1] |
| Plan Soll/Ist | unklar | unklar | teilweise: Ziele, Abo [C2] | teilweise: Kalender; Soll/Ist-Chart nicht geprüft [D1] | ja, Kalender mit Erfüllung in Farbe [E3] | teilweise: Wochenziel [F1] | ja, Chart «PlanAdherence» [G2] |
| Zeit in Zonen | ja [A1] | unklar | ja, Abo [C2][C3] | unklar | unklar | ja, pro Tag [F1] | ja [G1] |
| Leistungskurve | ja, Saisons im Vergleich [A2] | ja, 1/3/12 Monate [B1] | ja, zwei Zeiträume, Abo [C3] | ja, Bestwerte, Premium [D1] | ja, Modell [E1] | teilweise: Bestwerte und Kurve pro Fahrt [F2] | ja [G2] |
| W/kg | ja [A2] | unklar | ja, Abo [C3] | teilweise: für Auswahl [D2] | unklar | unklar | ja [G1] |
| Entkopplung | ja [A3] | unklar | unklar | ja, Premium [D3] | unklar | unklar | ja [G1] |
| Leistung bei festem Puls / EF | ja [A3] | unklar | unklar | ja, EF, Premium [D3] | ja, EF [E2] | unklar | ja, EF und Chart Puls/Watt [G1][G2] |
| Durability (nach X kJ) | ja [A4][A5] | teilweise: Stamina, Endurance Score, andere Grösse [B1] | unklar | teilweise: nur Handtest beschrieben, Verweis auf WKO5 [D4] | ja, typisch nach 1500 kJ; Stamina [E1] | unklar | unklar |
| KH-Zufuhr pro Fahrt | teilweise: Feld zum Eintragen [A6] | teilweise: Ernährung im Abo; Zufuhr je Fahrt unklar [B2] | unklar | teilweise: nur über Partner [D5] | unklar | unklar | unklar |
| KH-Verbrauch geschätzt | teilweise: Feld bleibt, Berechnung seit 10/2026 aus [A6] | unklar | unklar | ja, Schätzung, Premium [D6] | unklar | unklar | unklar |
| VAM | ja, Verlauf der Fahrt [A7] | unklar pro Anstieg | teilweise: nur kategorisierte Segmente [C4] | ja, für Auswahl [D2] | unklar | unklar | ja [G1] |
| Anstiege einzeln | teilweise: Community-Charts [A8] | teilweise: ClimbPro-Abschnitte [B3] | ja, über Segmente; Vergleich im Abo [C2][C4] | teilweise: Bereich von Hand [D2] | teilweise: Smart Segments [E3] | unklar | teilweise: Climb Rating [G1] |
| Zeitgewinn aus Gewicht und Watt | unklar | unklar | unklar | unklar | unklar | unklar | unklar |
| Passtag-Bereitschaft (kJ/Hm gegen Zieltag) | unklar | teilweise: Course Demands für eine gespeicherte Strecke [B4] | unklar | unklar | unklar | teilweise: kJ-Wochenziel [F1] | unklar |
| Höhenlage/Akklimatisation | unklar | ja, Akklimatisation [B1] | unklar | unklar | unklar | unklar | ja, «Effect of Altitude» [G1] |
| HRV, Schlaf, Ruhepuls | ja [A1] | ja [B1][B2] | unklar | ja, Premium [D6] | ja, Daten aus TrainingPeaks [E3] | unklar | ja, HRV [G1] |
| Befinden/RPE | ja [A1][A6] | unklar | teilweise: Anstrengung [C2] | ja, Premium [D6] | ja, gegen objektive Werte [E3] | unklar | unklar |
| W′bal | teilweise: eigener Chart [A1] | unklar | unklar | unklar | teilweise: dFRC, eigenes Modell [E2] | unklar | ja [G1] |
| Gewicht und Makros | teilweise: Gewicht ja [A1] | ja, Makros im Abo [B2] | unklar | teilweise: Partner [D5] | unklar | unklar | unklar |

Weitere Anbieter (nur Auffälliges, nicht vollständig geprüft):

| Anbieter | Relevant für uns | Quelle |
|---|---|---|
| Develo (gratis, setzt auf intervals.icu auf, vorgestellt 2026-12-26) | Leistung bei gleichem Puls mit Aussage «zu knapp, um es zu sagen»; Durability; Vergleich zweier Fahrten am selben Anstieg; Pacing | [H1] |
| Trainara (17,99 €/Monat) | Leistungsplan Anstieg für Anstieg aus GPX, Ernährungsplan inkl. Verpflegung unterwegs | [H2] |
| Velora Kletterzeit-Rechner (gratis) | Zeit aus Watt, Gewicht, Höhe; kein Bezug zu eigenen Trainingsdaten gefunden | [22] |
| Hexis | KH-Bedarf je Mahlzeit nach Trainingsplan | [H3] |
| VeloViewer | VAM und relative Leistung, nur kategorisierte Anstiege | [20] |
| TrainerRoad (ab 17,45 $/Monat) | FTP-Erkennung, automatische Ruhetage | [H4] |
| CoachCat (früher Optimize, von FasCat) | Training, Kraft und Ernährung, laut Store-Text mit Anpassung der Ernährung ans Training | [H5] |
| JOIN | Plan passt sich Verfügbarkeit und Leistung an, Ziel frei wählbar; Ernährung und Kraft im Studio nicht gefunden | [H6] |
| Cycling Diet | Dreimonatsplan mit Rad, Kraft und Mahlzeiten, Ziel Abnehmen | [H7] |

### 3. Was kaum jemand zeigt und Roger nützt

Beispiele für das Ziel «Berge». Allgemein gelesen: grösster Tag gegen das nächste Event, W/kg statt Zeit auf 1000 Hm.

«Nicht gefunden» heisst: in den geprüften Quellen nicht sichtbar. Es ist kein Beweis, dass es die Funktion nirgends gibt.

| Lücke | Was am nächsten kommt | Warum es bei uns geht |
|---|---|---|
| **Passtag-Bereitschaft**: grösster Tag und zwei Tage in Folge gegen 3000–4500 Hm, im Winter in kJ | Garmin Course Demands, Trainara (je eine Strecke) | kJ, Hm und Ziel sind gespeichert |
| **Zeit auf 1000 Hm**, Gewinn aufgeteilt in Gewicht und Watt | Velora (Rechner ohne Verlauf) | Gewicht, FTP und Ziel liegen in einer App |
| **KH/h aus dem Essprotokoll neben dem Puls-Drift** derselben Fahrt | intervals.icu-Feld, TrainingPeaks-Partner | Essprotokoll hat die Mahlzeit «während» |
| **Erster gegen letzten Anstieg des Tages** bei gleichem Puls | Develo vergleicht zwei Fahrten, WKO5 nach X kJ | Verlaufsdaten vorhanden, Rechnung neu |
| Rad, Kraft, Ernährung und Gewicht gegen denselben Phasenplan | CoachCat (alle drei Bereiche, Kopplung nicht geprüft), Trainara (Rad und Ernährung) | Kern der App |

### 4. Abgrenzung: Was die App ausmacht

| Merkmal | Bei uns | Bei anderen |
|---|---|---|
| Rad, Kraft und Ernährung in einer App | gebaut | CoachCat [H5], Cycling Diet [H7]; Rad und Ernährung: Trainara [H2]. **Kein Unterschied** |
| Plan passt sich an | gebaut, als Vorschlag | JOIN [H6], TrainerRoad [H4], Trainara [H2]. **Kein Unterschied** |
| Tiefe der Fahrtanalyse | Auswahl | intervals.icu ist stärker und unsere Datenquelle [A2][A3] |
| Befund in einem Bereich löst Vorschlag im anderen aus | gebaut (`engine/checkin_triggers.py`): FTP sinkt über zwei Tests → Defizit pausieren; Beine chronisch platt → Kraft reduzieren | nicht gefunden; bei CoachCat möglich, nicht geprüft |
| Regeln mit Quelle, Annahmen markiert, Roger bestätigt | gebaut | nicht gezielt geprüft |
| W/kg-Verlauf nach Watt- und Gewichtseffekt; KH/h neben Puls-Drift; grösster Tag gegen Ziel | geplant | nicht gefunden (Abschnitt 3) |

Folgerung (**Annahme**): Der Wert liegt in der Entscheidung, nicht im Chart. Ein Chart, der keine Entscheidung im Plan stützt, gehört eher zu intervals.icu.

## Offen / von Roger zu prüfen

- CoachCat, JOIN und Cycling Diet kenne ich nur aus Suchauszügen (Store-Texte, eigene Seiten), nicht aus Tests. Vor einer öffentlichen Aussage zur Abgrenzung CoachCat ausprobieren.
- Garmin Connect und TrainingPeaks habe ich nur über Handbücher und Artikel geprüft. Viele «unklar» liessen sich im eigenen Garmin-Konto in Minuten klären.
- Zielwert Passtag in kJ (2700–4050) ist gerechnet; beim ersten echten Passtag mit der gemessenen Arbeit abgleichen.
- Die Felder und Endpunkte von intervals.icu (z. B. `fatigue=kj0`) stammen aus der API-Beschreibung und sind mit echten Daten nicht getestet.
- KH-Zielwerte bei Magenproblemen individuell anpassen; bei gesundheitlichen Fragen Fachperson beiziehen.
- Zur Vorhersage von Passtagen aus Wochen-Höhenmetern habe ich keine Studie gefunden.

## Quellen

Alle abgerufen 2026-12-30.

**Studien und Fachliches**

- [1] Sanders 2017, Methods of Monitoring Training Load – https://doi.org/10.1123/ijspp.2016-0454
- [2] Impellizzeri 2020, Training Load and Injury – https://doi.org/10.4085/1062-6050-500-19
- [3] Jones 2024, The fourth dimension: physiological resilience – https://doi.org/10.1113/JP284205
- [4] Barsumyan 2025, Durability bei Amateuren – https://doi.org/10.3389/fspor.2025.1530162
- [5] Sánchez-Jiménez 2026, Übersicht Durability – https://doi.org/10.1007/s00421-025-05885-0
- [6] Forum intervals.icu, 1350 Anstiege von 33 Amateuren (nicht begutachtet) – https://forum.intervals.icu/t/three-ways-field-data-fooled-me-about-durability-1-350-climbs-33-amateurs/132461
- [7] Rothschild 2025, Entkopplung und VT1-Leistung – https://doi.org/10.1007/s00421-025-05815-0
- [8] TrainingPeaks, Aerobic Endurance and Decoupling – https://www.trainingpeaks.com/blog/aerobic-endurance-and-decoupling/
- [9] Clark 2019, KH und Critical Power nach 2 h – https://doi.org/10.1152/japplphysiol.00207.2019
- [10] Norte 2026, KH-Dosis und Critical Power nach 3 h – https://doi.org/10.1111/sms.70326
- [11] Forum intervals.icu, Carb utilisation and ingestion – https://forum.intervals.icu/t/carb-utilisation-and-ingestion-on-activities/78676
- [12] Martin 1998, Modell der Radleistung – https://pubmed.ncbi.nlm.nih.gov/28121252/
- [13] Jobson 2008, Skalierung am Berg – https://pubmed.ncbi.nlm.nih.gov/18213539/
- [14] Mieras 2014, Labor gegen draussen – https://pubmed.ncbi.nlm.nih.gov/24476776/
- [15] Impellizzeri 2020, Kritik an ACWR – https://doi.org/10.1123/ijspp.2019-0864
- [16] Foster 1998, Monotony/Strain – Med Sci Sports Exerc 30(7), nur über Sekundärangaben geprüft
- [17] Rosenblat 2025, Intensitätsverteilung – https://doi.org/10.1007/s40279-024-02149-3
- [18] Lillo-Beviá 2022, FTP gegen MLSS – https://pubmed.ncbi.nlm.nih.gov/31714462/
- [19] Capostagno 2016, submaximale Tests – https://pubmed.ncbi.nlm.nih.gov/27701968/
- [20] VeloViewer, VAM and Relative Power – https://blog.veloviewer.com/vam-and-relative-power-whats-that-all-about-then/ ; ergänzend arXiv 2403.03363 – https://arxiv.org/abs/2403.03363
- [21] Mateo-March 2022, Höhe und Leistung – https://doi.org/10.1249/MSS.0000000000002890 ; Townsend 2017 – https://doi.org/10.3389/fphys.2017.00180
- [22] Velora, Climb time calculator (Modell nach Martin 1998, Höhe nach Bassett 1999) – https://veloracycling.com/tools/climb-time-calculator
- [23] W′bal: https://pubmed.ncbi.nlm.nih.gov/28332113/ ; https://doi.org/10.1007/s00421-025-05912-0
- [24] Meta-Analyse HRV-gesteuertes Training – https://pmc.ncbi.nlm.nih.gov/articles/PMC8507742/
- [25] Saw 2016, subjektive gegen objektive Marker – https://doi.org/10.1136/bjsports-2015-094758
- [26] VO2max-Schätzung von Uhren – https://pmc.ncbi.nlm.nih.gov/articles/PMC11723475/

**Anbieter**

- [A1] https://www.intervals.icu/features/track/ · [A2] https://www.intervals.icu/features/power-curve/ · [A3] https://www.intervals.icu/features/analyze/ · [A4] https://forum.intervals.icu/t/fatigue-resistance/4396 · [A5] https://www.intervals.icu/connector/examples/durability/ · [A6] https://forum.intervals.icu/t/carb-utilisation-and-ingestion-on-activities/78676 und API-Beschreibung https://intervals.icu/api/v1/docs · [A7] https://forum.intervals.icu/t/vam-chart-on-ride-timeline/4512 · [A8] Forum-Themen 46900 und 127706
- [B1] Garmin-Handbuch Leistungsmesswerte – https://www8.garmin.com/manuals/webhelp/GUID-0221611A-992D-495E-8DED-1DD448F7A066/EN-US/GUID-A805A45B-D4A6-468B-A2E4-77325B876F52.html · [B2] https://www.garmin.com/en-US/blog/fitness/what-is-the-garmin-connect-performance-dashboard/ · [B3] ClimbPro, Garmin-Support (nur Suchauszug) · [B4] Edge-850-Handbuch – https://www8.garmin.com/manuals/webhelp/GUID-5BA20A50-BFFF-4418-AE4E-CA719C39EB05/EN-US/GUID-D8455F12-6A6C-412F-9341-CD6996EF31B9.html
- [C1] https://support.strava.com/hc/en-us/articles/216918477-Fitness-Freshness · [C2] https://support.strava.com/hc/en-us/articles/216917657-Strava-Subscription-Features · [C3] https://support.strava.com/hc/en-us/articles/216918457-Power-Curve · [C4] https://support.strava.com/en-us/articles/15402165-what-is-vertical-ascent-in-meters-vam-on-strava
- [D1] https://www.trainingpeaks.com/blog/what-you-get-with-trainingpeaks-premium/ · [D2] https://help.trainingpeaks.com/hc/en-us/articles/204071754-VAM · [D3] wie [8] · [D4] https://www.trainingpeaks.com/blog/build-fatigue-resistance/ und https://www.trainingpeaks.com/coach-blog/what-durability-data-can-not-measure/ · [D5] TrainingPeaks-Hilfe, Suche «fueling» (Partner Hexis, Fuelin) · [D6] https://help.trainingpeaks.com/hc/en-us/articles/41077784209165-Athlete-Home-Performance-Insights
- [E1] https://www.wko5.com/power-duration-science-explained und [D4] · [E2] https://www.wko5.com/dfrc und https://help.trainingpeaks.com/hc/en-us/articles/360030603652-Common-Athlete-Charts-In-WKO5 · [E3] https://www.trainingpeaks.com/wko5/ und https://www.wko5.com/wko-new-features
- [F1] https://support.zwift.com/en_us/zwift-fitness-tracking-SkUEwkHjkg · [F2] https://support.zwift.com/en_us/your-ride-report-HJ8dAVer
- [G1] Quellcode Kennzahlen – https://github.com/GoldenCheetah/GoldenCheetah/tree/master/src/Metrics · [G2] Quellcode Charts – https://github.com/GoldenCheetah/GoldenCheetah/tree/master/src/Charts
- [H1] https://forum.intervals.icu/t/develo-fitness-planning-and-3d-climb-replays-from-your-intervals-icu-rides/134508 · [H2] https://trainara.com/en · [H3] https://www.hexis.live/ · [H4] https://www.trainerroad.com/features/ · [H5] https://apps.apple.com/us/app/optimize-by-fascat/id1623245935 (Suchauszug) · [H6] https://join.cc/how-join-works/ (Suchauszug) · [H7] https://apps.apple.com/us/app/cycling-diet/id1572830314 (Suchauszug)
