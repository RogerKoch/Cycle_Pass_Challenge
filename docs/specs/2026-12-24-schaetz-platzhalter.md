# Schätz-Platzhalter für nicht erfassbares Essen (I4)
Stand: 2026-12-24 · Stufe: Feature

## Ziel
Essen, das sich nicht erfassen lässt (v. a. Feiertage), mit wenigen Klicks in Stufen schätzen, damit Tagesbilanz, Wochenreview und Energieverfügbarkeit nicht zu tief ausfallen.

## Nutzer & Kontext
Nur Roger, meist am Handy, Seite „Essen“. Bestehendes Deployment.

## Muss
- Knopf „≈ Schätzen“ bei Frühstück, Mittag und Abendessen öffnet ein Auswahlblatt mit 4 Stufen (kcal sichtbar) und der Option „für den ganzen Tag“.
- Stufen in % des Mahlzeit-Solls (Tagesablauf):

| Stufe | kcal | Eiweiss | KH | Fett |
|---|---|---|---|---|
| Leicht | 70 % | 70 % | 70 % | 70 % |
| Normal | 100 % | 100 % | 100 % | 100 % |
| Üppig | 150 % | 120 % | 140 % | Rest der kcal |
| Festessen | 200 % | 130 % | 170 % | Rest der kcal |

  Fett (g) = (kcal − 4 × Eiweiss − 4 × KH) / 9. Die Faktoren sind eine grobe Annahme, keine Recherche.
- „Für den ganzen Tag“: je ein Platzhalter für alle Mahlzeiten des Tagesplans inkl. Snacks. Mahlzeiten mit erfassten oder geplanten Einträgen bleiben unberührt (auch wenn nur der eingerechnete Snack oder Post-Shake erfasst ist). Sport-Verpflegung wird nicht geschätzt.
- Einzelne Mahlzeit bis heute mit offenem Plan-Eintrag: erst übernehmen oder löschen (sonst Doppelzählung).
- Erneutes Schätzen ersetzt den Platzhalter der Mahlzeit; löschen wie jeden Eintrag.
- Bis heute zählt der Platzhalter als gegessen, für künftige Tage als geplant.
- Eintrag sichtbar markiert („≈ Geschätzt: Üppig“).
- Zählt voll in Tagessumme, Wochenreview und Check-in; das Wochenreview nennt „x Tage mit Schätzung“.
- Ohne Basis-Tageswerte im Profil (kein Mahlzeit-Soll) kein Knopf.

## Nicht (bewusst ausgeschlossen)
- Platzhalter für Snacks einzeln oder für Sport-Verpflegung.
- Stufen oder Faktoren im Profil einstellbar.
- Alkohol separat.
- Ausschluss geschätzter Tage aus der Analyse.

## Mockup
[2026-12-24-schaetz-platzhalter-mockup.html](2026-12-24-schaetz-platzhalter-mockup.html) (Variante B: Auswahlblatt)

## Daten-Auswirkung
- Schema: neue nullable Spalte `estimate_level` in `food_log_entries`, `_ADDED_COLUMNS` reicht.
- Gespeichert: kcal und Makros sind ein Snapshot; ändert sich später das Soll, bleibt die Schätzung. Kein Replan, kein Datenscript.
- intervals.icu: kein Push.

## Akzeptanzkriterien
- [ ] Abendessen-Soll 600 kcal ergibt 420 / 600 / 900 / 1200 kcal.
- [ ] Makros folgen der Tabelle, 4 × Eiweiss + 4 × KH + 9 × Fett = kcal (bei „Normal“ und „Leicht“: Verteilung wie das Soll).
- [ ] „Ganzer Tag“ lässt erfasste Mahlzeiten unverändert.
- [ ] Zweites Schätzen derselben Mahlzeit erzeugt keinen Doppeleintrag.
- [ ] Zukünftiger Tag: Eintrag ist geplant und ändert das Ist nicht.
- [ ] Wochenreview zeigt die Anzahl Tage mit Schätzung.
- [ ] Bestehende DB startet mit der neuen Spalte; Tests grün.
- [ ] Blatt bei 375 px bedienbar, hell und dunkel.

## Offene Fragen
- Keine.
