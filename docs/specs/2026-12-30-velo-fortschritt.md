# Velo-Dashboard Etappe 2: Fortschritt
Stand: 2026-12-30 · Stufe: Feature · Status: von Roger freigegeben (2026-12-30) · Backlog I2 · Grundlage: [Review](2026-12-30-velo-dashboard-review.md) (N1, N2), [Recherche](../research/velo-kennzahlen-anbietervergleich.md)

## Ziel
Zwei Charts, die eine Entscheidung stützen: Wirkt das Training oder nur die Waage (Defizit halten oder pausieren)? Welche Belastung bin ich gewohnt (lange Fahrt verlängern oder halten)? Kein Zielbezug.

## Nutzer & Kontext
Roger, Handy und Desktop, Seite `/velo/`. Alle Daten sind gespeichert.

## Muss

**N1 W/kg im Verlauf** (ersetzt «FTP pro kg», gleicher Platz)
- Wert je Tag = letzte FTP ÷ Gewicht. Er beginnt am ersten Tag, an dem es beides gibt, und reicht bis heute. Jede gespeicherte FTP zählt, auch die aus intervals.icu übernommene; bei mehreren am selben Tag die zuletzt erfasste.
- Gewicht = Mittel der Check-ins aus den 14 Tagen bis und mit dem letzten Check-in (Roger, 2026-12-30). Der Wert ändert sich also nur mit einem neuen Check-in oder einer neuen FTP. Je Tag zählt der zuletzt erfasste Check-in.
- Chart: Linie, Punkte an Tagen mit Check-in oder neuer FTP (über 40 Punkten nur die Linie), senkrechte Linie mit Watt bei jeder neuen FTP. Antippen: Datum, W/kg, FTP mit Datum, Gewicht.
- Drei Zahlen darüber: Veränderung im Zeitraum, Anteil Watt, Anteil Gewicht. Verglichen wird der erste mit dem letzten Tag des Schiebers (Roger, 2026-12-30). Fehlt am ersten Tag ein Wert, gilt der erste vorhandene, und es steht «seit <Datum>» dabei.
- Rechnung: Watt-Effekt = ΔW × Mittel aus 1/kg vorher und nachher; Gewichtseffekt = Mittel der Watt × Δ(1/kg). Damit auch die gerundeten Zahlen aufgehen, wird der Gewichtsanteil als gerundete Veränderung minus gerundeter Watt-Anteil angezeigt.
- Text nach Vorzeichen: «durch mehr Watt» / «durch weniger Watt», «durch weniger Gewicht» / «durch mehr Gewicht». Ohne neue FTP im Zeitraum: Watt-Anteil 0,00 mit «gleiche FTP».
- Unter dem Chart: «Letzte FTP: 230 W vom 12.12.»
- Ohne FTP oder ohne Gewicht: «Braucht eine FTP und ein Gewicht aus einem Check-in.»

**N2 Grösster Tag** (ersetzt «Höhenmeter», gleicher Platz)
- Einheit Stunden. kJ scheiden aus: In der lokalen DB hat keine der 34 Fahrten draussen Leistungsdaten.
- Stunden eines Tages = Summe aller Fahrten, drinnen und draussen. Ohne Aufzeichnung zählt die Rückmeldung, nach derselben Regel wie bei «Stunden und Zonen».
- Säule je Woche = längster Tag. Durchgezogener Strich = grösste Summe zweier aufeinanderfolgender Tage, beide mit Fahrt; sonst kein Strich. Ein Paar über den Wochenwechsel (So + Mo) zählt zur Woche des zweiten Tags.
- Titel: grösster Tag der letzten Woche, laufende Woche als «diese Woche» benannt und heller.
- Zwei Zahlen darüber: grösster Tag und grösstes Tagespaar der gezeigten Wochen, je mit Datum.
- Antippen: Woche; Tag, Stunden, drinnen/draussen oder «laut Rückmeldung»; Höhenmeter dieses Tags, nur Fahrten draussen und nur wenn vorhanden; das Tagespaar mit Stunden.
- Die Wochensumme der Höhenmeter entfällt (Roger, 2026-12-30). Auf der Fahrt-Seite bleiben die Höhenmeter.

**Begleitend:** ⓘ-Texte und `frontend/hilfe/inhalt.md` anpassen. Der ⓘ-Text zu W/kg nennt den Unterschied: Check-in- und Profil-Seite und die Leistungskurve rechnen mit dem letzten Einzelgewicht. Nicht mehr gebrauchten Code von «FTP pro kg» und «Höhenmeter» entfernen.

## Nicht (bewusst ausgeschlossen)
- Ziellinie und «% des Events» (Etappe 4), Verpflegung (Etappe 3), kJ als Einheit oder Zusatz.
- W/kg auf Check-in- und Profil-Seite und in der Leistungskurve bleibt, wie es ist.
- Vorschlag «Defizit pausieren» aus dem Chart; die Regeln im Check-in-Review bleiben unverändert.
- Alles hier nicht Genannte bleibt 1:1 wie auf Prod.

## Mockup
[2026-12-30-velo-fortschritt-mockup.html](2026-12-30-velo-fortschritt-mockup.html) (Variante B, Beispielwerte). Geht für diese zwei Charts den älteren Skizzen vor.

## Akzeptanzkriterien
- [ ] 205 W / 74 kg → 230 W / 72 kg ergibt +0,42 W/kg, davon +0,34 Watt und +0,08 Gewicht
- [ ] Die zwei angezeigten Anteile ergeben immer die angezeigte Veränderung, auch bei sinkender FTP oder steigendem Gewicht
- [ ] Check-ins mit 73, 72 und 71 kg vor 20, 10 und 0 Tagen ergeben 71,5 kg; 30 Tage ohne neuen Check-in ändern den Wert nicht (Test)
- [ ] Vor der ersten FTP oder dem ersten Check-in gibt es keinen Wert; fehlt eines ganz, erscheint der Hinweis (Test)
- [ ] Schieben des Zeitraums rechnet die drei Zahlen neu, ohne neu zu laden
- [ ] Zwei Fahrten am selben Tag zählen als ein Tag mit der Summe (Test)
- [ ] So 2 h + Mo 1 h ergibt 3 h in der Woche des Montags; zwei Fahrtage mit einem Ruhetag dazwischen ergeben kein Paar (Test)
- [ ] Der grösste Tag ist nie länger als die Wochenstunden in «Stunden und Zonen», auch bei Rückmeldungen ohne Aufzeichnung (Test)
- [ ] Höhenmeter einer Fahrt drinnen erscheinen nirgends in diesem Chart (Test)
- [ ] «FTP pro kg» und die Karte «Höhenmeter» kommen auf `/velo/` und in der Tabelle «Velo-Seite» der Hilfe nicht mehr vor
- [ ] Werte per Maus, Finger und Pfeiltasten erreichbar; bei 375 px kein seitliches Scrollen
- [ ] Alle Tests grün; Screenshots vorher/nachher am Handy (375 px) und Desktop, hell und dunkel, mit einer DB-Kopie

## Daten-Auswirkung vor Deploy
- **Schema:** keine Änderung, `_ADDED_COLUMNS` bleibt.
- **Gespeicherte Ableitungen:** keine. Alles wird pro Abruf gerechnet, kein Replan und kein Datenscript.
- **intervals.icu:** kein Push. Fehlen Höhenmeter älterer Fahrten, holt sie «Historie erneut laden».
- **Rückgängig:** PR zurücknehmen genügt.

## Offene Fragen
- Keine blockierende. Das Fenster von 14 Tagen ist eine **Annahme**: nach dem ersten Blick auf Prod-Daten prüfen. Bei wöchentlichem Wiegen mittelt es 2–3 Werte.
