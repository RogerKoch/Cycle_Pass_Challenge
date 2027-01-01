# Velo-Dashboard Etappe 3: Verpflegung
Stand: 2026-12-31 · Stufe: Feature · Status: von Roger freigegeben (2026-12-31) · Backlog I5 · Grundlage: [Review](2026-12-30-velo-dashboard-review.md) (N3), [Sportverpflegung](../research/tagesablauf-sportverpflegung.md), [Anbietervergleich](../research/velo-kennzahlen-anbietervergleich.md)

## Ziel
Ein Chart und eine Karte beantworten: Esse ich unterwegs genug, oder muss ich mehr mitnehmen? Gezeigt wird die Zufuhr in g Kohlenhydrate (KH) pro Stunde gegen das Ziel der Essen-Seite, nicht gegen einen geschätzten Verbrauch. Kein Bezug zu einem sportlichen Ziel.

## Nutzer & Kontext
Roger, Handy und Desktop, Seiten `/velo/`, Fahrt und Essen. Alle Daten sind gespeichert. In der lokalen DB gibt es 24 Tage mit «Während dem Training» (7.11. bis 26.12.2026), je 1–4 Einträge am selben Tag oder am Vortag erfasst. Das Erfassen bleibt darum, wie es ist.

## Muss

**A Gleiches Ziel vor und nach der Fahrt** (Essen-Seite; zuerst, als eigener Commit)
- **Hart bleibt hart** (Roger, 2026-12-31): Ist die Einheit laut Plan oder laut Messung hart, gilt sie für die Verpflegung als hart. Eine Rückmeldung geht dem Plan vor; als ausgelassen gemeldet zählt nur die Messung. Heute ersetzt der Import die Intensität durch den Schnitt der Fahrt, und Pausen drücken ihn unter die Grenze.
- **Volle Minuten** (Roger, 2026-12-31): Für die Verpflegung wird die Dauer abgerundet; 60:20 gilt als 60 min, 120:22 als 120 min.
- Beides gilt für alles, was an dieser Intensität und Dauer hängt: KH während der Fahrt, Post-Mahlzeit, Tagestyp. Der Verbrauch in kcal kommt weiter aus der Messung.
- Ausnahme wie heute: Ramp-Test bis 60 min braucht nur Wasser.

**B Verlauf «Verpflegung»** auf `/velo/` (neue Karte am Schluss des Rasters)
- **Darstellung geändert (Roger, 2027-01-01):** ein Balken je Tag mit Fahrt und KH-Ziel, in Prozent des Mindestziels (untere Grenze) dieses Tages, mit einer Ziellinie bei 100 %. Die Punkte mit Zielstreifen waren nicht leserlich. Gleich breite Plätze statt Zeitachse; «zu wenig» als Umriss. Tage mit «nur Wasser» fehlen.
- Wert = gegessene KH aus «Während dem Training» ÷ Dauer, gerundet auf ganze g/h. Ziel und Dauer sind genau die des Tagesplans der Essen-Seite.
- **Ziel erreicht** = gerundeter Wert ab der unteren Grenze. Über der oberen Grenze gibt es keine Warnung.
- Titel: «15 von 24 Tagen im Ziel» (nur erfasste Tage); Legende: «2 nicht erfasst».
- Der Verlauf beginnt am ersten Tag mit einem gegessenen Eintrag «Während dem Training». Davor wäre alles «nicht erfasst»; der Altwert «Training» (bis 3.11.) mischt vor, während und nach und zählt nicht.
- Antippen: Datum und Fahrzeit; «Ziel erreicht» oder «zu wenig»; Tabelle mit Gegessen und Ziel, je total und pro Stunde; bei mehreren Fahrten «2 Fahrten zusammen»; ohne Aufzeichnung «laut Rückmeldung».
- Ohne Einträge: «Braucht Einträge «Während dem Training» im Essprotokoll.»

**C Karte «Verpflegung»** auf der Fahrt-Seite, direkt nach «Puls-Drift»
- Zeigt g/h, gegessene Gramm mit Dauer, Ziel in g/h und ob es erreicht ist. Sie gilt für die ganze Fahrt, auch wenn ein Ausschnitt gewählt ist.
- Erscheint, wenn es ein KH-Ziel oder einen Eintrag gibt, auch ohne Puls-Drift. Mit Eintrag, aber ohne Ziel: «Wasser hätte gereicht».
- Bei zwei Fahrten am Tag: Tageswert mit «beide Fahrten zusammen, das Protokoll kennt nur den Tag».

**Was als erfasst zählt**

| Protokoll | Anzeige |
|---|---|
| Einträge gegessen | g/h |
| Eintrag mit 0 g KH (Salz, Schnelleintrag 0) | 0 g/h, bewusst nichts gegessen |
| kein Eintrag | «nicht erfasst», offener Kreis, nie 0 |
| nur geplante Einträge | «nicht erfasst», Hinweis «geplant, nicht übernommen» |
| Schätz-Platzhalter | betrifft den Chart nicht: Sport-Verpflegung wird nie geschätzt |
| Eintrag an einem Tag ohne Fahrt (Kraft) | erscheint nicht |

Rad und Kraft am selben Tag: Es gilt das Rad-Ziel, alle Einträge «während» zählen zur Fahrt.

**Begleitend:** ⓘ-Text (Rechnung, Ziel, 0-g-Eintrag, Tageswert). `frontend/hilfe/inhalt.md`: Velo-Seite ergänzen; bei «Verpflegung unterwegs» beide Stufentabellen und die Regeln aus A nennen.

## Ziel-Stufen: Widerspruch in den Unterlagen

| Quelle, Code | nur Wasser | mittlere Stufe | 60–90 g/h |
|---|---|---|---|
| Massnahmenplan, `sport_fueling`: gilt mit Basis-Tageswerten im Profil, also für Roger | bis 60 min, nicht hart | über 60 bis 120 min: 40–60 | über 120 min oder hart |
| Ernährungsplan §4, `intra_fueling`: gilt ohne Basiswerte und rund um Events | unter 75 min, auch hart | 75–150 min: 30–60 | über 150 min, oder hart ab 75 min |

Entscheid (Roger, 2026-12-31): so lassen. Der Chart übernimmt immer das Ziel, das die Essen-Seite an dem Tag zeigt. Die Essen-Seite nennt als Menge die Mitte des Bereichs (71 min hart: 89 g), der Chart den Bereich (71–107 g).

## Nicht (bewusst ausgeschlossen)
- Durability-Test N4 (danach), Ziellinie N5 (Etappe 4), Vergleich mit geschätztem KH-Verbrauch.
- Knopf «Nichts gegessen» und andere Änderungen am Erfassen; Zuordnung eines Eintrags zu einer einzelnen Fahrt.
- Wochenschnitt, Trennung drinnen/draussen, Flüssigkeit, Natrium, Zusammenhang mit der Puls-Drift als eigener Chart.
- Alles hier nicht Genannte bleibt 1:1 wie auf Prod.

## Mockup
[2026-12-31-velo-verpflegung-mockup.html](2026-12-31-velo-verpflegung-mockup.html) (Balken in Prozent des Mindestziels, echte Werte vom 31.12.2026).

## Akzeptanzkriterien
- [x] Sweet Spot 3×12, 71:28 min, gemessen 75 % der FTP: Ziel vor und nach dem Import 60–90 g/h, Essen-Seite 89 g (Test)
- [x] Locker geplant, hart gefahren: 60–90 g/h. Als ausgelassen gemeldet, locker gefahren: Ziel nach Messung (Test)
- [x] Lockere Fahrt 60:20: nur Wasser; 61:00: 40–60 g/h; 120:22: 40–60 g/h; 121:00: 60–90 g/h (Test)
- [x] Ramp-Test mit 60:20 Aufzeichnung: nur Wasser, erscheint nicht im Verlauf (Test)
- [x] Der Verbrauch in kcal eines Tages mit Import ist vor und nach der Änderung gleich (Test)
- [x] 57,6 g in 71 min ergeben 49 g/h; Ziel 60–90: nicht erreicht. 59,6 g/h zeigt 60 und gilt als erreicht (Test)
- [x] Zwei Fahrten am selben Tag ergeben einen Punkt über die gesamte Dauer, auf beiden Fahrt-Seiten gekennzeichnet (Test)
- [x] Kein Eintrag und nur Geplantes ergeben «nicht erfasst», ein Eintrag mit 0 g KH ergibt 0 g/h (Test)
- [x] Fahrten vor dem ersten Eintrag, Tage mit nur Kraft und der Altwert «Training» erscheinen nicht (Test)
- [x] Ziel im Verlauf, auf der Fahrt-Seite und im Tagesplan der Essen-Seite sind für denselben Tag gleich, auch an einem Event-Tag (Test)
- [x] Mit der lokalen DB vom 2026-12-31: 24 erfasste Tage, davon 15 mit erreichtem Ziel, 2 nicht erfasst (30. und 31.12.)
- [x] Schieben des Zeitraums rechnet die Zahlen neu, ohne neu zu laden
- [x] Werte per Maus, Finger und Pfeiltasten erreichbar, auch nicht erfasste Tage; bei 375 px kein seitliches Scrollen
- [ ] Alle Tests grün; Screenshots vorher/nachher am Handy (375 px) und Desktop, hell und dunkel, mit einer DB-Kopie (offen: Vorher-Bilder nur am Handy hell)
- [x] Balken ab 100 % und «Ziel erreicht» stimmen überein; 0 g bleibt sichtbar; wenige und viele Fahrten sind lesbar
- [x] Tage mit nachimportierter Fahrt fehlen in Verlauf und Karte: Der Tagesplan kennt diese Fahrten nicht (ergänzt nach dem Review, Test)

## Daten-Auswirkung vor Deploy
- **Schema:** keine Änderung, `_ADDED_COLUMNS` bleibt.
- **Gespeicherte Ableitungen:** kein Replan, kein Datenscript. Das Soll wird pro Abruf gerechnet und ändert sich darum auch rückwirkend, samt Wochenreview: vergangene Intervalltage steigen (18.11.: rund +30 g KH, +117 kcal), lockere Tage mit gut 60 min sinken (rund −50 g KH, −200 kcal). Das Gegessene bleibt gleich.
- **intervals.icu:** kein Push.
- **Rückgängig:** PR zurücknehmen genügt.

## Offene Fragen
- Keine blockierende. **Annahme:** Ein Eintrag «Während dem Training» gilt für die ganze Trainingszeit des Tages. Lokale DB ≠ Prod: nach dem Deploy den Verlauf auf Prod ansehen.
