# Pässe-Planung: Cockpit für die Passsaison
Stand: 2027-01-02 · Stufe: Feature · Status: von Roger freigegeben (2027-01-02) · todo #9, Backlog I3 (Etappe 2: I10)

## Ziel
Aus einer Liste wählt Roger die Pässe, die er fahren will. Die App macht daraus sinnvolle Radtage mit Startort. Roger passt sie an und setzt das Datum; Essen und Erholung plant die App dann automatisch ein.

## Nutzer & Kontext
Roger, Handy und Desktop, neue Seite `/passuebersicht/`. Anreise mit dem Auto, also zurück zum Start. Grundlage ist `Schweizer_Alpenpaesse_Liste.xlsx`: 199 Einträge (182 Pässe, 17 Sackgassen) mit Höhe, Name, Region und Typ, ohne Anstiegsdaten und Koordinaten. Die früher erwähnte Cluster-Datei wurde nicht gefunden; der Tourenkatalog ersetzt sie.

## Muss

**A Passliste**
- Suchen, nach Region, Höhe und Status filtern, als Ziel markieren.
- Status je Pass: offen, Ziel, geplant (in einem Radtag), gefahren.
- Eigenen Pass ergänzen, der nicht in der Liste steht (Name, Höhe, Region, Typ).

**B Tourenkatalog** (Datei im Repo)
- Rund 30–40 Touren (Rundtouren, auch Hin-und-zurück-Strecken; Start gleich Ziel), einmalig mit KI-Hilfe recherchiert: Startort, Pässe in Reihenfolge, km, Hm, übliche Passöffnung, Quelle. Roger gibt den Katalog frei, bevor er verwendet wird.
- Sanetsch und Männlichen: Zufahrt und Befahrbarkeit zuerst prüfen (`docs/architecture.md`).
- Im Betrieb kein KI- und kein Kartendienst. Neue Touren kommen über Claude Code dazu.

**C Radtage vorschlagen**
- Die App deckt die Zielpässe mit möglichst wenigen Touren ab, höchstens 4500 Hm pro Tag.
- Form: Einzeltag oder 2-Tages-Block mit Übernachtung. Welche Touren zusammen einen Block bilden, steht im Katalog.
- Zielpässe ohne passende Tour erscheinen unter «Noch ohne Tour».

**D Anpassen**
- Änderbar: Name, Pässe, Startort, km, Hm, Dauer, Autofahrzeit (von Hand, freiwillig), Notiz. Löschen und eigenen Radtag anlegen.
- Die Dauer ist aus km und Hm geschätzt und überschreibbar.

**E Pässe nachträglich hinzufügen** (Roger, 2027-01-02)
- Ein neuer Zielpass löst **keine Neuplanung** aus. Radtage, die angepasst, terminiert oder gefahren sind, ändert die App nie von selbst.
- Zum neuen Pass zeigt die App passende Möglichkeiten, Roger wählt:
  1. einen Radtag ohne Datum durch eine Katalog-Tour ersetzen, die den neuen Pass zusätzlich enthält
  2. neuer Radtag aus dem Katalog
  3. eigener Radtag, oder vorerst «Noch ohne Tour»
- «Offene neu vorschlagen» rechnet nur unveränderte Radtage ohne Datum und Pässe ohne Tour neu. Vor dem Übernehmen zeigt die App, was sich ändert.
- Wird ein Ziel abgewählt, das in einem Radtag steckt, fragt die App, ob der Pass auch dort wegfällt.

**F Termin und Trainingsplan**
- Roger setzt das Datum. Daraus entsteht ein Event «Tour», bei einem Block zwei an aufeinanderfolgenden Tagen. Taper, Carb-Loading, Essen und Erholung kommen aus der bestehenden Event-Logik.
- Standard ist Priorität C (2 Tage Taper), umstellbar.
- Verschieben, Dauer ändern oder Löschen des Radtags zieht das Event mit. Bei einem solchen Event verweist die Trainingsseite auf die Pässe-Seite.
- Warnung ohne Sperre: weniger Abstand zum letzten Radtag als die Erholungstage der Event-Logik; Datum ausserhalb der üblichen Passöffnung.

**G Gefahren**
- Nach dem Datum bestätigt Roger den Radtag mit einem Tipp, einzelne Pässe lassen sich abwählen. Diese bleiben Ziel.
- Ein Pass zählt einmal, auch wenn er mehrmals gefahren wird. Alle Fahrdaten bleiben gespeichert (Grundlage für Etappe 2).

**Übersicht:** Pässe gefahren von Zielpässen, Radtage terminiert, nächster Radtag, Radtage ohne Datum, Pässe ohne Tour.

## Etappe 2 (eigene Spec, Backlog I10)
Gefahrene Touren schön darstellen und Planung samt Erreichtem auf Wunsch öffentlich zeigen. Dort zu entscheiden: was öffentlich ist. Ausgangslage: keine Körper- und Ernährungsdaten, keine GPS-Spur ab Wohnort, kommende Termine nicht öffentlich.

## Nicht (bewusst ausgeschlossen)
- Automatische Verteilung auf die Saison, GPX, Kartenansicht, GPS-Erkennung, Live-Passstatus, Wetter.
- Berechnete Anreisezeit; der Wohnort wird nirgends gespeichert.
- VAM und Gewichtseffekt (I6), Zielprofile (I9).

## Umsetzungsplan
[2027-01-02-paesse-planung-plan.md](2027-01-02-paesse-planung-plan.md)

## Mockup
[2027-01-02-paesse-planung-mockup.html](2027-01-02-paesse-planung-mockup.html) (Variante B, Werte sind Beispiele)

## Daten-Auswirkung
Neue Tabellen, keine Änderung an bestehenden Daten. Liste und Katalog liegen als Dateien im Repo und werden mit dem Deploy aktualisiert. Radtage brauchen einen Verweis auf ihr Event. Kein Push zu intervals.icu nötig.

## Akzeptanzkriterien
- [ ] Alle 199 Einträge sind sichtbar, Suche und Filter funktionieren bei 375 px Breite.
- [ ] Aus gewählten Zielen entstehen Radtage; jeder Zielpass liegt in einem Radtag oder unter «Noch ohne Tour», kein Tag aus dem Katalog hat über 4500 Hm.
- [ ] Nach einem neuen Zielpass sind angepasste, terminierte und gefahrene Radtage unverändert (Test).
- [ ] «Offene neu vorschlagen» ändert nichts ohne Bestätigung.
- [ ] Ein Radtag mit Datum erscheint im Kalender samt Taper, Essen und Erholung; Verschieben und Löschen hinterlassen kein verwaistes Event (Test).
- [ ] Ein 2-Tages-Block plant an Tag 2 eine Tour, keine Erholungsfahrt (Test).
- [ ] Beide Warnungen erscheinen und blockieren nicht.
- [ ] Bestätigte Pässe zählen als gefahren, abgewählte bleiben Ziel.
- [ ] Jede Tour im Katalog hat eine Quelle, Roger hat ihn freigegeben.

## Offene Fragen
- Keine. Die Formel für die geschätzte Dauer steht im Umsetzungsplan.
