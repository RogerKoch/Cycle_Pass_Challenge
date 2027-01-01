# Status
Aktualisiert: 2027-01-01 · Branch: main

## Jetzt gerade
Velo-Dashboard (I2): Etappe 1 «Kern bereinigen» (PR #86) und Etappe 2 «Fortschritt» (PR #87) sind deployed. Etappe 3 «Verpflegung» (PR #88) ist seit 2027-01-01 gemergt, **noch nicht deployed**. Richtung: allgemeiner Kern, das Ziel liefert nur die Ziellinie; Etappen 1–5 im [Review](specs/2026-12-30-velo-dashboard-review.md).
Die Komprimierung in Caddy ist auf Prod. Leistungszonen in intervals.icu: Z3 von 90 auf 87 % FTP umgestellt (Roger, 2026-12-30); Fahrten bis 2026-12-28 haben noch 90 %.

## Nächste Schritte
1. PR #88 deployen (Roger, über `server-infra`; kein Schema, kein Replan, kein Push). Danach auf Prod ansehen: Chart «Verpflegung» mit echten Einträgen; das KH-Soll vergangener Tage auf der Essen-Seite ändert sich rückwirkend.
2. Velo-Seite auf Prod ansehen (#86 und #87): Leistungskurve in W/kg (lokal nur Testwerte); Trendgerade bei «Leistung bei 135 bpm» (Mindestwerte 5 Tage und 28 Tage sind eine Annahme, `vTrend` in `frontend/velo/charts.js`); «W/kg im Verlauf»: passt das Gewichtsmittel über 14 Tage zu den echten Check-ins (Annahme, `WEIGHT_MEAN_DAYS` in `backend/engine/velo_metrics.py`)?
3. Velo weiter: Durability-Test (I5) oder Etappe 4 Ziellinie (I2), je zuerst die Spec.
4. An der nächsten Fahrt mit Leistung prüfen, ob Z3 bei 87 % endet (Soll bei FTP 249: 217 W).
5. Audit-Mediums aus `docs/audits/2026-12-08-2.md` (Roger setzt selbst um: „Befunde aus docs/audits/2026-12-08-2.md umsetzen“). Empfehlung: UI-07, UI-02 umsetzen; SEC-14 ist teilweise erledigt (Caddy setzt HSTS, `nosniff`, `Referrer-Policy`, `X-Frame-Options`), offen ist die CSP; UI-13, UI-19 per ADR akzeptieren oder ins Backlog.
6. Prod-DB als lokale Analyse-Kopie holen (optional): zurückgestellt, Roger kopiert von Hand. Spec `docs/specs/2026-12-14-prod-db-analysekopie.md`, noch kein Code.
7. Handy: alte Icons Training/Ernährung löschen, CPC neu hinzufügen und offline testen.
8. Waage/Wellness-Sync (todo #11): am 2026-12-08 war intervals.icu-Wellness inaktiv. Aktivieren oder manuell erfassen.
9. Erholungswoche (todo #31, Rest): in Base keine planmässige Erholungswoche, obwohl die Recherche alle 3 Wochen empfiehlt; Titel nennen dort die ungekürzte Dauer.
10. Sport-Produkte (todo #30, Rest): ON-Nährwerte von der Dose eintragen, Melone-Werte prüfen.
11. Pässe-Planung (todo #9): freigegeben, benötigt die Pass-Excel-Dateien.
12. Multi-User (todo #6): eine DB mit `user_id` + Login (ADR 0001), Spec → Architect, nicht terminiert.
13. kcal aus K/F/P berechnen, low prio (todo #19).
14. Aus dem Security-Review vom 2026-12-26 (freiwillig): Offline-Cache beim Logout leeren (`frontend/shared/nav.js` leert ihn seit 2026-12-08 beim Abmelden; klären, ob das Review mehr meinte); Dependabot-Alerts einschalten; entscheiden, ob das Repo öffentlich bleibt (enthält Server-IP und Körperdaten).
15. Übrige Ideen und Todos: `docs/BACKLOG.md` (T2, I3, I6, I7, I9).

## Offene Fragen / wartet auf Roger
- Verpflegung: Ein Intervalltag gilt auch bei kurzer, lockerer Fahrt (oder lockerem Lauf) als hart, Ziel 60–90 g/h, ausser er ist als ausgelassen oder geändert gemeldet. So lassen?
- Build 2 W3–4: auch indoor rund 8,4 h/Woche, Budget ist 6–8 h. So lassen oder kürzen?
- Priorität im Fach-Backlog: #31 Erholungswoche oder #9 Pässe-Planung?

## Stolpersteine (nicht vergessen)
- Login: Die Session hängt am `PASSWORD_HASH`. Logout entwertet ein kopiertes Cookie nicht, dafür neuen Hash erzeugen (`hash-password`) und Dienst neu starten. Cookie-Pfad = Proxy-Präfix.
- cpc2 läuft nicht (laut `server-infra`); bei Inbetriebnahme eigenen `SECRET_KEY` verwenden.
- Lokale DB ≠ Prod. Auswertungen auf der lokalen `alpenpaesse.db` zeigen nicht zwingend Rogers echten Plan. DB nur Prod → lokal, nie zurück (`docs/architecture.md`).
- Formatter-Hook formatiert `.py` nach Edit/Write auf 88 Zeichen um, das Repo nutzt ca. 120 und hat keine Formatter-Konfiguration. Diff vor dem Commit prüfen.
- Indoor-Kürzung: gilt ab 120 min in allen Phasen; eine manuelle Dauer am Tag geht vor. Quelle `docs/research/indoor-wintertraining.md` (Coaching-Praxis, Studienzahlen nur aus Abstracts).
- `docs/research/*.md` sind massgeblich und werden nie gekürzt. kcal-Ziel 2.480 ist final (nicht 2.550).
- Secrets in `instance/config.py` bzw. `instance2/` – nicht versioniert, nicht lesen.
- Service Worker (`frontend/heute/sw.js`, Cache `cpc-v1`): Bei Änderungen am Caching die Version hochzählen.
- Gemeinsame Helfer von Heute, Training und Essen stehen in `frontend/shared/core.js`, die Formular-Seiten nutzen `ui.js`; nicht beide zusammen einbinden. Profil- und Datumsprüfung der Routen: `backend/api/common.py`.
- DB-Logik nach `backend/services/` (nicht in Routen oder `engine/`). Seiten-CSS ohne Hex/rgb, Farben nur als Token in `shared.css`.
- Browser-Prüfung in der Pane: temporäre Launch-Config mit leerem `CPC_INSTANCE_DIR` und DB-Kopie, Port 5059 (5060 nicht freigegeben), danach zurücksetzen.
- Zwift-Export: einmalig intervals.icu → Settings → Zwift → Connect nötig.
- `docs/research/event-vorbereitung.md`: Werte aus Zusammenfassungen, Primärquellen noch gegenprüfen.
- CI (`.github/workflows/ci.yml`) prüft bei jedem PR alle Tests und ruff nur auf echte Fehler (`E9,F63,F7,F82`); 68 Stil-Befunde und 104 unformatierte Dateien sind bewusst offen. Lokal: `python -m pytest backend/tests` (958 grün, Venv `C:\dev\virtualenvs\cycle_pass_challenge`).
- Schätz-Platzhalter: Makro-Faktoren sind eine Annahme; kcal-Faktoren stehen in `engine/meal_estimate.py` und `frontend/ernaehrung/app.js` (Test hält sie gleich).

- Verpflegung: Hart gilt, wenn Plan/Rückmeldung oder Messung hart ist; volle Minuten (60:20 = 60). Der Chart übernimmt das Ziel aus `build_plan`. Tage mit nachimportierter Fahrt (`history`) fehlen dort, weil der Tagesplan sie nicht kennt.
- Puls-Drift: überall der Wert von intervals.icu und nur bei lockeren Fahrten ab 90 min (`long_ride_decoupling`, Rogers Entscheid 2026-12-30). Watt und Puls der Hälften auf der Fahrt-Seite lassen das Einfahren weg und ergeben darum nicht genau denselben Wert.
- «W/kg im Verlauf»: Die Aufteilung in Watt und Gewicht rechnet `wkgChange` im Browser (`frontend/velo/charts.js`); ihr Test startet Node und wird ohne Node übersprungen.
- Anbieter-Vergleich `docs/research/velo-kennzahlen-anbietervergleich.md`: Studien nur auf Abstract-Ebene, Anbieter nur über Hilfeseiten und Suchauszüge geprüft.

## Zuletzt erledigt
- 2027-01-01: Velo Etappe 3 gemergt (PR #88, Spec `docs/specs/2026-12-31-velo-verpflegung.md`): Verpflegungsziel vor und nach der Fahrt gleich, Chart «Verpflegung» in % des Mindestziels, Karte auf der Fahrt-Seite
- 2026-12-31: Velo Etappe 2 gemergt und deployed (PR #87, Spec `docs/specs/2026-12-30-velo-fortschritt.md`): «W/kg im Verlauf» und «Grösster Tag» ersetzen «FTP pro kg» und «Höhenmeter»
- 2026-12-30: Velo-Review (I8) mit Recherche, Etappenplan und Skizzen; Etappe 1 umgesetzt, gemergt und am 2026-12-31 deployed (PR #86, Spec `docs/specs/2026-12-30-velo-kern-bereinigen.md`)
- 2026-12-30: auf Prod geprüft: Fahrt-Seite, «≈ Schätzen» am Handy, Chip-Felder im Profil, Komprimierung in Caddy
- 2026-12-29: Code vereinfacht (PR #85): gemeinsame Frontend-Helfer, Routen-Prüfungen, `build_plan` in `services/day_plan.py`; Verhalten unverändert, deployed (Roger)
