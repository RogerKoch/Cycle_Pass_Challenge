Alle Werte, Abkürzungen und Formeln – kurz erklärt. Beispiele rechnen mit 49 Jahren, 173 cm, 74 kg,
20 % Körperfett.

<a id="ablauf"></a>

## 1 · So funktioniert die App

| Schritt | Was passiert |
|---|---|
| 1. Startwerte | Alter, Grösse, Programmstart, Gewicht/Körperfett von der Waage, später FTP. |
| 2. Pläne | Daraus entstehen drei abgestimmte Pläne: **Rad**, **Kraft**, **Ernährung** – alle in derselben Phase. |
| 3. Wöchentlich | Waage (Gewicht, Körperfett, Muskeln) + kurzer Fragebogen (Schlaf, Beine, Hunger, Rücken, Anstrengung). |
| 4. Review | Die App prüft feste Regeln und **schlägt** Anpassungen vor. Du bestätigst – nichts passiert automatisch. |
| 5. Alle 6–8 Wochen | Neuer FTP-Test → Zonen und Watt-Vorgaben werden neu berechnet. |

Trainings aus Garmin (über intervals.icu) zählen als Ist-Werte: sie ersetzen die Schätzung für den Tag.

<a id="begriffe"></a>

## 2 · Begriffe A–Z

<a id="alltag"></a>

### Alltagsfaktor (Alltag/Beruf)
- **Was:** wie viel du dich im Alltag bewegst – ohne Sport. Einstellbar unter Profil → Training.
- **Wozu:** Grundumsatz × Alltagsfaktor = Tagesbedarf ohne Training. Das Training rechnet die App separat dazu,
  darum hier **nicht** mitzählen.

| Stufe | Beispiel | Faktor |
|---|---|---|
| nur sitzend | kaum Bewegung, wenig gehen | 1,2 |
| Büro | sitzend, etwas gehen | 1,45 |
| gemischt sitzend/stehend | Lehrer, Verkauf mit Sitzanteil | 1,65 |
| überwiegend stehend/gehend | Handwerk, Pflege, Gastro | 1,85 |
| körperlich schwer | Bau, Landwirtschaft | 2,1 |

- **Beispiel:** Büro: 1.581 × 1,45 = **2.293 kcal**; körperlich schwer: 1.581 × 2,1 = **3.320 kcal**.

<a id="deload"></a>

### Deload / Erholungswoche
- **Was:** eine Woche mit deutlich weniger Training.
- **Wozu:** der Körper wird in der Erholung stärker, nicht im Training.
- **Wann:** planmässig in Build 1 (jede 3. Woche), als Vorschlag im Review, wenn die Erholung kippt (siehe
  [Regeln](#regeln)), oder selbst gestartet.
- **Selbst starten:** Training → Woche → „Erholungswoche aktivieren“. Gilt ab heute bis Sonntag der angezeigten Woche:
  jede Radeinheit wird 40 % kürzer bei gleicher Intensität (Ramp-Test bleibt), das kcal-Ziel sinkt mit. Kraft bleibt
  unverändert, eine von Hand gesetzte Dauer hat Vorrang. „Erholungswoche beenden“ stellt heute und die Folgetage wieder her.

<a id="defizit"></a>

### Defizit
- **Was:** so viele kcal isst du pro Tag weniger, als du verbrauchst.
- **Wozu:** Fettabbau. 350 kcal/Tag ergeben grob 0,3 kg Fett pro Woche.
- **Berechnung:** 350 kcal/Tag in den Phasen Base und Build 1, sonst 0. Das Review kann es in 100-kcal-Schritten
  verkleinern.

<a id="diaetpause"></a>

### Diät-Pause
- **Was:** 7 Tage essen auf Erhaltung (Defizit 0).
- **Wozu:** nach 6–10 Wochen Defizit sinkt Stoffwechsel und Motivation – die Pause setzt das zurück.

<a id="ea"></a>

### Energy Availability (EA, Energieverfügbarkeit)
- **Was:** wie viel Energie nach dem Training für den Rest des Körpers übrig bleibt.
- **Wozu:** Frühwarnung. Unter 30 kcal pro kg FFM drohen Leistungsabfall, Muskelabbau, Hormonstörungen (RED-S).
- **Berechnung:** (gegessene kcal − Trainings-kcal) ÷ FFM.
- **Beispiel:** (3.100 − 1.184) ÷ 59,2 kg = **32,4 kcal/kg FFM** → ok.

<a id="ffm"></a>

### FFM (fettfreie Masse)
- **Was:** alles am Körper ausser Fett: Muskeln, Knochen, Organe, Wasser.
- **Wozu:** Basis für Protein und Zielgewicht – sie soll beim Abnehmen gleich bleiben.
- **Berechnung:** Gewicht × (1 − Körperfett % ÷ 100).
- **Beispiel:** 74 kg × 0,80 = **59,2 kg**.

<a id="ftp"></a>

### FTP (Functional Threshold Power)
- **Was:** die Leistung in Watt, die du etwa eine Stunde lang halten kannst.
- **Wozu:** Grundlage für alle Trainingszonen und Watt-Vorgaben.
- **Berechnung:** 75 % deiner besten 1-Minuten-Leistung im Ramp-Test. Optional manuelle Korrektur in %
  (Ramp-Test überschätzt Fahrer mit starkem Sprint oft um 3–5 %).
- **Beispiel:** beste Minute 300 W → FTP **225 W**.
- **Direkt eintragen:** Im Formular „oder FTP direkt (W)“ statt der 1-Minuten-Leistung. Der Eintrag gilt sofort und bleibt massgeblich, bis ein neuerer Test oder eine Änderung in intervals.icu kommt.
- **Automatisch:** Ändert sich der FTP in intervals.icu (Einstellungen für Rad), übernimmt die App ihn beim nächsten Sync als neuen Eintrag (Quelle „intervals.icu“). Ein manueller Ramp-Test gilt, bis sich der intervals.icu-Wert wieder ändert.

<a id="grundumsatz"></a>

### Grundumsatz (BMR) / Ruheumsatz (RMR)
- **Was:** kcal, die der Körper in völliger Ruhe pro Tag braucht.
- **Wozu:** Ausgangspunkt für das Kalorienziel.
- **Berechnung:** geschätzt mit Mifflin-St Jeor: 10 × kg + 6,25 × cm − 5 × Alter + 5.
  Sobald ein **gemessener** RMR (Diagnostik) eingetragen ist, ersetzt er die Schätzung.
- **Beispiel:** 740 + 1.081 − 245 + 5 = **1.581 kcal**.

<a id="hm"></a>

### Hm (Höhenmeter)
- **Was:** Summe aller Anstiege einer Fahrt. Ziel der Passsaison: 3.000–4.500 Hm pro Tag.

<a id="kfa"></a>

### Körperfett % (KFA)
- **Was:** Anteil Fett am Körpergewicht, gemessen von der Garmin-Waage.
- **Wozu:** zeigt, ob du Fett oder Muskeln verlierst. Die Waage misst ungenau, aber der **Trend** ist brauchbar.

<a id="makros"></a>

### Makros (Makronährstoffe)
- **Was:** Protein, Kohlenhydrate (KH), Fett – in Gramm pro Tag.
- **Berechnung:** siehe [Ernährung](#ernaehrung).

<a id="phase"></a>

### Phase
- **Was:** Trainingsabschnitt mit eigenem Ziel (z. B. Base = Grundlage). Rad, Kraft und Ernährung wechseln
  gemeinsam die Phase.
- **Ablauf:** siehe [Rad](#rad).

<a id="skala"></a>

### Problem-Skala 0–3 (Fragebogen)
- **Was:** 0 = kein Problem · 1 leicht · 2 deutlich · 3 stark. Die Antworten sind je Frage konkret formuliert:

| Frage | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| Schlaf schlecht | erholt geschlafen | etwas unruhig | deutlich zu kurz / oft wach | kaum geschlafen |
| Beine platt | frisch | leicht müde | schwer, Watt fehlen | leer, kein Antritt |
| Dauerhunger | normal | öfter Appetit | ständig hungrig trotz Plan | Heisshunger, kaum zu stoppen |
| Rücken nach langen Fahrten | keine Beschwerden | leichtes Ziehen | Schmerz, der nachwirkt | stark, Alltag beeinträchtigt |
| Anstrengung höher bei gleicher Leistung | normal | etwas höher | Z2 fühlt sich wie Tempo an | gleiche Watt kaum haltbar |

- **Wozu:** ab **2 (deutlich)** prüft die App eine Regel (z. B. Rücken → Core täglich).

<a id="reds"></a>

### RED-S
- **Was:** relativer Energiemangel im Sport – zu wenig essen für das Trainingspensum.
- **Folgen:** Leistung sinkt, Infekte, Muskelabbau. Darum die EA-Kontrolle.

<a id="ramp"></a>

### Ramp-Test
- **Was:** Zwift-Test: Start 100 W, jede Minute +20 W, bis nichts mehr geht. Dauer ca. 15–20 min.
- **Wozu:** liefert die beste 1-Minuten-Leistung → FTP.

<a id="ruhehf"></a>

### Ruhe-HF / HRV
- **Was:** Ruhepuls am Morgen / Herzfrequenz-Variabilität (aus Garmin).
- **Wozu:** Ruhepuls **+5 Schläge** oder HRV **−10 %** über mehrere Tage = Erholung kippt.

<a id="sweetspot"></a>

### Sweet Spot
- **Was:** 88–94 % der FTP – knapp unter der Schwelle.
- **Wozu:** viel Trainingswirkung bei noch vertretbarer Ermüdung.

<a id="tagestyp"></a>

### Tagestyp
- **Was:** Einordnung des Tages für die Kohlenhydrate.

| Tagestyp | Wann | KH pro kg |
|---|---|---|
| Ruhetag | kein Training | 3 g |
| moderater Tag | Kraft oder kurze/lockere Ausfahrt | 5 g |
| langer/harter Tag | ab 2 h Rad oder Intervalle/Tempo | 7 g |

<a id="taper"></a>

### Taper
- **Was:** die letzten Wochen vor der Passsaison oder vor einem [Event](#events): Umfang −40 bis −60 %, Intensität bleibt.
- **Wozu:** frisch und in Topform in die Saison bzw. ins Event starten.

<a id="zielgewicht"></a>

### Zielgewicht
- **Was:** Gewicht, bei dem du bei gleicher FFM 16 % Körperfett hättest (Ziel-KFA anpassbar).
- **Berechnung:** FFM ÷ (1 − 0,16).
- **Beispiel:** 57 kg ÷ 0,84 = **67,9 kg**.

<a id="zonen"></a>

### Zonen (Z1–Z7)
- **Was:** Intensitätsbereiche in % der FTP (Modell nach Coggan).
- **Tabelle:** siehe [Rad](#rad).

<a id="rad"></a>

## 3 · Rad

<a id="zonentabelle"></a>

### Trainingszonen

Berechnung: Zone = Prozent × FTP. Beispiel mit FTP 225 W.

| Zone | % FTP | Watt | Gefühl |
|---|---|---|---|
| Z1 aktive Erholung | bis 55 % | bis 123 | ganz locker |
| Z2 Grundlage | 55–75 % | 124–168 | Unterhaltung problemlos |
| Z3 Tempo | 76–87 % | 171–195 | zügig, Sätze statt Gespräch |
| Sweet Spot | 88–94 % | 198–211 | hart, aber lange haltbar |
| Z4 Schwelle | 95–105 % | 214–236 | ca. 20–60 min maximal |
| Z5 VO2max | 106–120 % | 239–270 | 3–8 min maximal |
| Z6/Z7 anaerob | über 120 % | über 270 | Sekunden bis 1–2 min |

Ohne FTP zeigt die App die Vorgaben nur in % – Watt kommen nach dem ersten Ramp-Test.

<a id="phasen"></a>

### Phasen

Die Phasen laufen ab dem Programmstart nacheinander ab.

| Phase | Dauer | Schwerpunkt Rad | Kraftphase | Defizit |
|---|---|---|---|---|
| Wiedereinstieg | 2 Wochen | locker, v. a. Z2 | 1 | nein |
| Base | 8 Wochen | Grundlage, Sweet Spot, Kraftausdauer am Berg | 1 | ja |
| Build 1 | 8 Wochen | Schwelle, Over-Unders | 2 | ja |
| Build 2 | 5 Wochen | VO2max, Back-to-Back-Tage | 3 | nein |
| Peak/Taper | 5 Wochen | passspezifisch, dann Umfang runter | 3 | nein |
| Passsaison | offen | Erhalt: 1 Intervall-Einheit/Woche | 3 | nein |

**FTP-Tests** sind fest eingeplant (jeweils Samstag): Wiedereinstieg Woche 1, Base Woche 8, Build 1 Woche 6,
Build 2 Woche 5.

<a id="zwift"></a>

### Zwift-Workouts
Die Radeinheiten der nächsten 7 Tage landen automatisch als Workout in Zwift.

| Schritt | Was passiert |
|---|---|
| App → intervals.icu | sofort nach jeder Kalender-Änderung (Tauschen, Anpassen, Absagen) und beim Öffnen der App (max. alle 30 min) |
| intervals.icu → Zwift | macht intervals.icu selbst; in Zwift unter *Workouts → Custom → Intervals.icu* bzw. auf dem Home-Screen |

- **Einmalig nötig:** intervals.icu → Settings → Zwift → *Connect*.
- **FTP:** Vorgaben sind % FTP – Zwift rechnet mit seiner eigenen FTP. FTP in Zwift und intervals.icu gleich halten.
- **%-Bereiche** (z. B. Sweet Spot 88–94 %) werden als Mittelwert vorgegeben (ERG-Modus).
- Abgesagte Tage werden in intervals.icu wieder entfernt; erledigte Tage bleiben unverändert.
- **Fallback:** In der Tagesansicht „Zwift-Workout laden (.zwo)“ antippen und die Datei nach
  `Dokumente\Zwift\Workouts\<Zwift-ID>\` kopieren (nur PC/Mac).

### Trainings-kcal
- **Mit Leistungsmesser (Garmin-Import):** 1 kJ Arbeit ≈ 1 kcal Verbrauch.
- **Ohne Leistung / Planung:** Tabellenwert pro Stunde je nach Intensität, auf dein Gewicht umgerechnet.

| Intensität | kcal/h bei 74 kg |
|---|---|
| leicht / Rekom | 503 |
| moderat / Grundlage | 592 |
| zügig / Tempo | 740 |
| Intervalle | 888 |
| sehr hart | 1.169 |

Garmins eigener Kalorienwert wird nicht verwendet (ohne Leistung oft zu tief).

<a id="velo"></a>

### Velo-Seite
Formstand und Verläufe aus den Fahrten von intervals.icu (Zwift, Garmin).

| Wert | Bedeutung |
|---|---|
| Fitness | Trainingsbelastung über rund 6 Wochen; steigt langsam |
| Ermüdung | Belastung der letzten rund 7 Tage |
| Form | Fitness minus Ermüdung, Namen sind Faustregeln: über 20 Übergang, 5 bis 20 Frisch, −10 bis 5 Ausgeglichen, −30 bis −10 Aufbau, darunter Sehr müde (orange) |
| Leistung bei 135 bpm | Watt, die du bei diesem Puls trittst (Fahrten mit mindestens 20 min in Puls-Zone 2); drinnen und draussen getrennt, Trendgerade ab 5 Tagen über 4 Wochen |
| Puls-Drift | wie stark der Puls gegen die Leistung wegdriftet (lockere Fahrten ab 90 min, Wert von intervals.icu); 5 % ist ein Richtwert |
| Stunden und Zonen | gefahren gegen geplant, aufgeteilt nach Puls- oder Leistungszonen aus intervals.icu; grau = ohne Zonendaten; abgesagte Tage zählen im Soll mit |
| Leistungskurve | beste Watt je Dauer, gewählter Zeitraum gegen den gleich langen davor; W/kg mit dem letzten Gewicht des jeweiligen Zeitraums |
| W/kg im Verlauf | letzte FTP ÷ Gewicht (Mittel der Check-ins aus den 14 Tagen bis zum letzten Check-in); die Veränderung im Zeitraum ist aufgeteilt in den Anteil der Watt und den des Gewichts. Check-in, Profil und Leistungskurve rechnen mit dem letzten Einzelgewicht |
| Grösster Tag | längster Tag je Woche in Stunden, drinnen und draussen; Strich = zwei Fahrtage in Folge. Höhenmeter des Tags beim Antippen, nur draussen |
| Verpflegung | gegessene Kohlenhydrate pro Stunde («Während dem Training» im Essprotokoll ÷ Fahrzeit) in Prozent des Mindestziels (untere Grenze vom [Ziel des Tages](#fueling)); Balken ab der Linie = Ziel erreicht, Gramm beim Antippen. Offener Kreis = nicht erfasst; bewusst nichts gegessen: Eintrag mit 0 g KH. Mehrere Fahrten am Tag zählen zusammen |
| Seite einer Fahrt | Tag im Kalender antippen → «Fahrt ansehen»: Strecke (nur draussen), Verlauf mit Ausschnitt, Intervalle (Soll aus dem Plan, Ist), Zeit in Zonen; bei lockeren Fahrten ab 90 min die Puls-Drift samt Watt und Puls der 1. und 2. Hälfte; Verpflegung, wenn es ein Ziel oder einen Eintrag gibt. Die Karte lädt Kacheln von OpenStreetMap |

- **Historie laden:** holt einmalig bis zu 12 Monate Fahrten. Kalender und kcal vergangener Tage ändern sich nicht.

<a id="paesse"></a>

### Pässe
Liste mit 199 Schweizer Pässen und Sackgassen, nach Höhe sortiert. Am Handy unter **Mehr**; im Läufer-Profil
ausgeblendet.

- **Ziel:** antippen markiert einen Pass, den du fahren willst. Gespeichert wird sofort.
- **Filter:** Name, Kanton oder Nachbarland, Mindesthöhe und Status lassen sich kombinieren.
- **Eigener Pass:** ergänzt einen Pass, der nicht in der Liste steht, und markiert ihn als Ziel. Nur eigene Pässe lassen sich löschen.
- **Info:** öffnet die Beschreibung auf quäldich.de oder paesse.info, wo ein Link bekannt ist.

<a id="kraft"></a>

## 4 · Kraft

<a id="kraftphasen"></a>

### Kraftphasen

| Kraftphase | Sätze | Wiederholungen | Pause | Tempo |
|---|---|---|---|---|
| 1 Anatomische Anpassung | 2–3 | 15–25 | 60–90 s | langsam & kontrolliert |
| 2 Kraft-/Muskelaufbau | 3 | 8–12 | 60–90 s | 2–3 s absenken |
| 3 Kraftausdauer & Erhalt | wie Übung | 10–15 | 45–60 s | kontrolliert, einzelne schwer-langsame Sätze |

Die Kraftphase folgt der Rad-Phase (Tabelle [Phasen](#phasen)). Neue Übungen kommen ab Phase 2 bzw. 3 dazu.

### Einheiten
- **Einheit A** (Mo): Push, Core, Gesäss. **Einheit B** (Do): Pull, Core, Beinstabilität. Je 50–55 min.
- Ab Build 2: nur noch 1 Einheit pro Woche (Mo, abwechselnd A/B).
- Kraft und harte Rad-Einheit am selben Tag: zuerst Rad, Kraft mit mindestens 6 h Abstand.
- **Abschluss:** jede Einheit endet mit der Mobility-Routine (5–10 min).
- **Beine platt** (Regel): Beinübungen fallen weg, je Übung 1 Satz weniger (≈ −20 %).
- **Rücken** (Regel): McGill Big 3 (Curl-Up, Side Plank, Bird Dog) täglich mit der Mobility.

<a id="kraft-fokus"></a>

### Kraft-Fokus
Wählbar unter Profil → Training. Der Fokus kommt **obendrauf** (ca. +10 min pro Einheit), der Rest bleibt wie geplant.

| Fokus | Krafteinheiten | Mobility |
|---|---|---|
| Kein Fokus | wie geplant | wie geplant |
| Bauch/Core | +1 Satz auf Core-Übungen · A: Plank · B: Plank (Phase 1) bzw. Reverse Crunch/Leg Raises (ab Phase 2) | + McGill Big 3 täglich |
| Oberkörper | +1 Satz auf Zug/Druck/Schulter · A: Scapular Push-ups · B: Band Pull-Aparts (Phase 1) | – |
| Beine/Gesäss | +1 Satz auf Bein-/Gesäss-Übungen · A: Clamshells · B: Step-ups · immer 2–3 Wdh. in Reserve | – |
| Mobility | – | +1 Satz je Drill, Pigeon fest |

- **Beine schonen:** Der Bein-Fokus pausiert in Peak/Taper, in der Passsaison und solange „Beine platt“ aktiv ist –
  dann zählt das Radtraining.

<a id="uebungen-tauschen"></a>

### Übungen tauschen
Unter Profil → Training → „Kraft-Material“ wählst du, was du hast: **Nur Körpergewicht**, **Einfache Bänder** oder **NEOLYMP-Set**. Jedes Profil hat seine eigenen Übungen (z. B. Brustpresse und Rudern mit Bänderstange statt Liegestütz und Tischrudern, mit Fotos aus dem NEOLYMP-Plan). Core-Übungen bleiben immer Körpergewicht. Danach lassen sich einzelne Übungen durch Alternativen ersetzen. Sätze, Pause und Phasenfenster bleiben wie beim Original.

- **Pro Übung** im Training („Übung tauschen“): Alternative wählen oder zurück zum Original.
- Ein Tausch gilt **dauerhaft**, bis du ihn wieder änderst – nicht nur für einen Tag. Beim Wechsel des Material-Profils werden alle Tausche zurückgesetzt.
- Die Stufe aus dem Kraft-Benchmark (z. B. „Füsse erhöht“) gilt nur für die Originalübung.

<a id="kraft-benchmark"></a>

### Kraft-Benchmark
Kurzer Test (ca. 10 min) unter Check-in → Kraft erfassen – Standard alle 4 Wochen, unter Profil → Training auf 2–8 Wochen einstellbar.
Ist er fällig, erinnert das Check-in-Review. Teiltests sind erlaubt; es zählt der neueste Wert je Test.

| Test | So testen | Was die App daraus macht |
|---|---|---|
| Liegestütze am Stück | saubere Wdh. in deiner Variante | ab 12 Wdh. → nächste Variante, ab 20 Wdh. zwei Stufen (Wand → Inkline → Knie → Standard → Füsse erhöht → Deficit); auf der letzten Stufe: Tempo 3 s runter |
| Rudern am Stück | saubere Wdh., Ausführung wählen: Tisch (Inverted Rows), Handtuch an der Tür, Band oder Rucksack | Tisch/Handtuch: ab 12 → Füsse erhöht; Band/Rucksack: ab 12 → Band stärker bzw. Rucksack schwerer. Wechselst du die Ausführung, gilt der neue Test als neuer Ausgangswert (Diagramm nur je Ausführung). Vorbelegt ist bei „Einfache Bänder“ und „NEOLYMP-Set“ Band, bei „Nur Körpergewicht“ Handtuch. |
| Side Plank | Sekunden, schwächere Seite, Knie/gestreckt | Knie ab 20 s → gestreckt |
| Single-Leg Glute Bridge | Halten in s, schwächere Seite | ab 60 s → einbeinig, sonst beidbeinig |
| Plank | Halten in s | Plank ≥ 2 min **und** Side Plank gestreckt ≥ 30 s → Hollow Body/Pallof schon vor ihrer Phase |

In der Krafteinheit steht dann „Deine Stufe: …“ statt der ganzen Progressionsliste. Stufen-Übungen (Liegestütz, Rows,
Glute Bridge) laufen mit 8–15 Wdh. und 2–3 Wdh. in Reserve; die Phase bestimmt nur Sätze und Pause.
Unter den Testwerten zeigt die App das **Ziel bis zum nächsten Test** (Testwert + 10 %, mindestens +1).
Die Schwelle 12 Wdh. ist eine Coach-Regel (3 × 12 sauber), Details und Quellen in `docs/research/Kraftprogression-Ergaenzung.md`;
Reihenfolgen und Meilensteine stammen aus der Kraft-Recherche.

**Meilensteine** (Kraft-Recherche): W8 Standard-Liegestütz sauber · W12 Single-Leg Glute Bridge 60 s, Side Plank
gestreckt 30 s · W16 Bulgarian Split Squat 3× 10 · W20 Plank 2 min · W24 Re-Test aller Werte.

- **Flacher Bauch:** Gezielter Fettabbau am Bauch (Spot Reduction) funktioniert nicht. Der Bauch wird flacher über
  das Kaloriendefizit (Fettabbau) plus Core-Training (Spannung, Haltung). Der Core-Fokus verstärkt den zweiten Teil.

<a id="ernaehrung"></a>

## 5 · Ernährung

<a id="kcalziel"></a>

### Kalorienziel pro Tag

Die App rechnet jeden Tag neu – aus dem, was an diesem Tag trainiert wird.

| Baustein | Berechnung | Beispiel (2 h Grundlage) |
|---|---|---|
| Grundumsatz | Mifflin-St Jeor (oder gemessener RMR) | 1.581 |
| Alltag | Grundumsatz × [Alltagsfaktor](#alltag) (Büro 1,45) | 2.293 |
| + Rad | Trainings-kcal (siehe [Rad](#rad)) | + 1.184 |
| + Kraft | 300 kcal pro Einheit | + 0 |
| − Defizit | 350 kcal in Base/Build 1 | − 350 |
| **= Ziel** | | **3.127 kcal** |

Ruhetag im Beispiel: 2.293 − 350 = **1.943 kcal**.

<a id="makroziele"></a>

### Makros

| Nährstoff | Berechnung | Beispiel |
|---|---|---|
| Protein | 2,6 g pro kg FFM | 59,2 × 2,6 = **154 g** |
| Fett | 0,95 g pro kg Gewicht | 74 × 0,95 = **70 g** |
| Kohlenhydrate | 3 / 5 / 7 g pro kg je [Tagestyp](#tagestyp) | moderater Tag: 74 × 5 = **370 g** |

Protein richtet sich nach der FFM, damit es beim Abnehmen nicht mitsinkt.

### Mahlzeiten

| Mahlzeit | kcal | Hinweis |
|---|---|---|
| Frühstück | 25 % vom Rest | Grundversorgung |
| Snack 1 | 200 | vor dem Training: schnelle KH, wenig Fett |
| Mittagessen | 30 % vom Rest | kalt oder Mikrowelle |
| Snack 2 | 250 | direkt nach dem Training: KH + 20–25 g Protein |
| Abendessen | 30 % vom Rest | Erholung |

„Rest“ = Tagesziel minus beide Snacks. Protein wird ähnlich auf die Hauptmahlzeiten verteilt, KH und Fett folgen dem kcal-Anteil der Mahlzeit.

Im Ernährungs-Tagebuch zeigt jede Mahlzeit Ist / Soll (kcal, Protein, KH und Fett) aus dieser Tabelle, in derselben Reihenfolge.

**Training nach der Arbeit:** Unter Profil → Training lassen sich die Wochentage markieren (Standard Di–Fr), an denen du nach der Arbeit und vor dem Abendessen trainierst. An solchen Tagen mit Training entfällt Snack 2: Snack 1 ist das Pre-Workout am Nachmittag, das Abendessen die Post-Workout-Mahlzeit (kcal und Protein von Snack 2 wandern ins Abendessen). Das Tagesziel bleibt gleich.

<a id="tagesablauf"></a>

### Tagesablauf (Basis-Tageswerte)

Sind im Profil die **Basis-Tageswerte** (kcal, Eiweiss, KH, Fett) eingetragen, z. B. aus einem Massnahmenplan, ersetzt der Tagesablauf die Formelberechnung: Tagesziel = Basis + Sport-Verpflegung, **ohne Defizit**. Ohne diese Werte gelten die Abschnitte oben. Das Feld **Defizit (kcal/Tag)** ist standardmässig 0 (Erhaltung); ein Wert mindert Kohlenhydrate und Fett der Hauptmahlzeiten, Eiweiss und Sport-Verpflegung bleiben.

| Zeit | Slot | Menge (Basis 2.050 kcal) |
|---|---|---|
| ≤ 1 h nach Aufstehen | Frühstück | 550 kcal |
| Vormittag | Zwischenmahlzeit | 275 kcal |
| Mittag | Mittagessen | 555 kcal |
| Nachmittag | Zwischenmahlzeit | 250 kcal |
| 30–60 min vor dem Training | Pre | ca. 120 kcal, 25 g KH |
| während dem Training | Intra | Wasser / 40–60 / 60–90 g KH pro Stunde je nach Dauer und Intensität |
| nach dem Training | Post | ca. 220 kcal (nach langen oder harten Einheiten ca. 370), mit 28–30 g Eiweiss |
| Abend | Abendessen | 420 kcal |

- **Training nach der Arbeit (18:00, Tage aus dem Profil bzw. Tages-Umstellung):** Post-Workout und Abendessen fallen zusammen (Abendessen direkt nach dem Training). Ein Teil des Abendessens kann der Post-Shake sein. Das ist spät, die Menge darf bei wenig Hunger sinken.
- **Training am Vormittag (10:00):** Der Vormittags-Snack entfällt, seine kcal gehen ins Mittagessen. Der Post-Shake ist eine eigene Mahlzeit direkt nach dem Training, das Mittagessen folgt frühestens 45 min später.
- **Max. kcal pro Mahlzeit (Profil, Standard 800):** Ist eine Mahlzeit grösser, wird der Rest anteilig auf andere Mahlzeiten verteilt (zuerst die späteren). Tagesziel und Makros bleiben gleich. Leer lassen = kein Limit.
- Rad und Kraft laufen im selben Block (Rad, dann Kraft); Pre/Post gibt es einmal pro Tag.
- **Wochenreview** (Essen → Woche, die 7 Tage vor dem gewählten Tag): vergleicht jede Mahlzeit gegen diese Mengen. Hinweise gibt es unter anderem über 110 % (kcal, KH) und unter 90 % (kcal, Eiweiss, Fett).

<a id="fueling"></a>

### Verpflegung unterwegs

Mit Basis-Tageswerten im Profil (Tagesablauf):

| Fahrt | KH pro Stunde |
|---|---|
| bis 60 min, nicht hart | keine, Wasser reicht |
| über 60 bis 120 min | 40–60 g |
| über 120 min oder hart (Intervalle/Tempo) | 60–90 g, Glukose und Fruktose gemischt |

Ohne Basis-Tageswerte und rund um Events:

| Fahrt | KH pro Stunde |
|---|---|
| unter 75 min | keine, Wasser reicht |
| 75–150 min | 30–60 g |
| über 150 min oder Intervalle/Tempo | 60–90 g, Mischung 2:1 Glukose:Fruktose |

Das Ziel bleibt vor und nach der Fahrt gleich: Eine Einheit gilt als hart, wenn sie es laut Plan (oder deiner Rückmeldung) oder laut Messung ist, auch wenn Pausen den Schnitt drücken. Gezählt werden volle Minuten, 60:20 gilt als 60 min.

Ausnahme Ramp-Test (bis 60 min): während der Fahrt nur Wasser, obwohl er intensiv ist.

Nach der Ausfahrt: 1,0–1,2 g KH pro kg in den ersten Stunden.

<a id="events"></a>

### Events (Rennen & Touren)

Trägst du im Training unter **Events** ein Rennen oder eine Tour ein (Datum, erwartete Dauer, Priorität A/B/C),
plant die App Training und Ernährung drumherum automatisch um. Nichts davon wird gespeichert – löschst du das
Event, gilt wieder der Standardplan.

| Tag | Training | Ernährung |
|---|---|---|
| Taper (A: 14 Tage, B: 7, C: 2) | Volumen sinkt (A: 80 % → 50 %, B: 70 % → 55 %, C: 80 %), Intensität bleibt | Defizit: A halb ab T-14, A/B aus ab T-7 |
| T-3 bis T-1 | T-1: Opener (3 kurze Antritte); keine Kraft ab T-1 (A/B ab T-2) | Carb-Loading, Defizit aus |
| Eventtag | Event mit erwarteter Dauer, kein Zwift-Workout | Frühstück 3–4 h vorher, unterwegs 30–90 g KH/h, danach 1,0–1,2 g/kg/h |
| Recovery | 1 Tag (unter 2 h), 2 Tage (2–4 h), 3 Tage (länger): nur locker, keine Beinkraft in den ersten 48 h | Defizit bleibt aus, Protein 2,0–2,2 g/kg |

**Carb-Loading** (nur bei mindestens 90 min Dauer und Priorität A/B):

| Event | T-3 | T-2 | T-1 |
|---|---|---|---|
| A, ab 150 min | 7 g/kg | 9 g/kg | 10 g/kg |
| A/B, 90–149 min (und B ab 150 min) | normal | 7 g/kg | 8,5 g/kg |
| unter 90 min oder Priorität C | normal | normal | 7 g/kg |

- **Fett** sinkt an T-2/T-1 auf 0,8 g pro kg Gewicht, Ballaststoffe runter, damit der Magen am Start leer und die Speicher voll sind.
- **Kalorien** steigen an Ladetagen automatisch: das Tagesziel folgt den Kohlenhydraten.
- **Gewicht:** 1–2 kg mehr auf der Waage sind Wasser (rund 2,7 g Wasser pro g Kohlenhydrate), kein Fett. Check-ins von T-3 bis R+3 zählen deshalb nicht für den Gewichtstrend.
- **Beispiel:** 70 kg, Priorität A, 4 h: T-1 = 10 g/kg ≈ 700 g KH.

<a id="regeln"></a>

## 6 · Check-in-Regeln

Die App **schlägt vor** – angewendet wird erst, wenn du bestätigst. „Defizit −100 kcal“ wird nur
vorgeschlagen, solange ein Defizit läuft.

| Auslöser | Vorschlag |
|---|---|
| Gewicht fällt schneller als 0,7 % pro Woche (2-Wochen-Trend) | Defizit −100 kcal |
| Gewicht stagniert 2–4 Wochen trotz Defizit | Defizit −100 kcal |
| Zielgewicht erreicht | Erhaltung (Defizit 0) |
| 6–10 Wochen Defizit ohne Pause | Diät-Pause 7 Tage |
| EA im Schnitt unter 30 kcal/kg FFM (7 Tage) | Defizit −100 kcal |
| FTP sinkt über zwei Tests | Defizit 7 Tage pausieren, Fettabbau neu bewerten |
| FTP stagniert über zwei Tests | Erholungswoche |
| Schlaf oder Anstrengung ≥ 2, Ruhepuls +5 oder HRV −10 % | Erholungswoche sofort |
| Beine platt ≥ 2 in zwei Fragebögen nacheinander | Kraft reduzieren (4 Wochen) |
| Rücken ≥ 2 | Core täglich (4 Wochen) |
| Dauerhunger ≥ 2 | Defizit −100 kcal |

Zusätzlich erinnert die App an fällige Check-ins (Waage + Fragebogen, wöchentlich) und an geplante FTP-Tests.

<a id="quellen"></a>

## 7 · Quellen

| Thema | Grundlage |
|---|---|
| Zonen, FTP | Coggan-Leistungszonen; Zwift Ramp-Test |
| Grundumsatz | Mifflin-St Jeor (1990) |
| Rad-kcal | Ainsworth Compendium of Physical Activities (MET) |
| Gewichtsverlust | Garthe et al. (2011): max. 0,7 %/Woche bei Athleten |
| Energy Availability | RED-S-Konsens (IOC) |
| Rumpf | McGill Big 3 |
| Events (Taper, Carb-Loading, Fueling, Recovery) | Burke et al. (2011); ACSM/AND/DC (2016); Bosquet et al. (2007); Mujika & Padilla (2003) – Details in `docs/research/event-vorbereitung.md` |

Die vollständigen Recherchen mit allen Quellen liegen im Projekt unter `docs/research/`.
