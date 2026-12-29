# Status
Aktualisiert: 2026-12-29 · Branch: main

## Jetzt gerade
Ladezeit (#84) und Vereinfachung (#85) sind gemergt (2026-12-29), Deploy steht aus (`git pull`, Dienst neu starten; keine Daten-Schritte). Lokal mit DB-Kopie und 30 ms Latenz laden die Seiten in 0,20–0,35 s (gemessen vor #85), auf dem Server nicht gemessen. Komprimierung in Caddy: PR server-infra#6 offen, Caddyfile nicht validiert (`caddy validate` auf dem Server).
Security-Fix (PR #76) ist gemergt und deployed (Roger, 2026-12-26), Login funktioniert. Auf dem Server sind `certifi 2026.11.20` und `Werkzeug 3.1.9` installiert (Roger, 2026-12-26).
I4 Schätz-Platzhalter («≈ Schätzen» auf der Essen-Seite, PR #75) ist gemergt und deployed (Roger, 2026-12-24). Velo-Dashboard (I2): Datenschicht (#77) und Seite `/velo/` (#79) und neue Charts (#80, Etappe 1a; #81, Etappe 1b) gemergt und deployed (Roger, 2026-12-28). Fahrt-Seite (#82, Etappe 2a: Karte, Höhenprofil, Verlauf, Zonen) gemergt und deployed (Roger, 2026-12-28); ob die Karte am Handy lädt, ist nicht bestätigt. Intervalle Soll/Ist und Puls-Drift (#83, Etappe 2b) gemergt und deployed (Roger, 2026-12-29). Nach dem Deploy auf Prod: `backup-db`, dann auf der Velo-Seite «Historie laden». Für die Zonen in intervals.icu die Leistungszonen auf 55/75/87/105/120/150 % FTP stellen. Leistungskurve noch auf Prod mit echten Daten prüfen. Nächstes: Dashboard-Review (Backlog I8): welche Charts helfen.
Offen ist ein Anzeigeproblem: Roger sieht im Profil unter „Training“ die Chip-Felder im Desktop-Vollbild nicht (siehe unten).

## Nächste Schritte
0. #84 und #85 deployen, danach einen Eintrag auf der Essen-Seite speichern und die Fahrt-Seite öffnen (beides nicht im Browser geprüft). server-infra#6 prüfen und mergen.
1. Audit-Mediums aus `docs/audits/2026-12-08-2.md` (Roger setzt selbst um: „Befunde aus docs/audits/2026-12-08-2.md umsetzen“). Empfehlung: UI-07, UI-02 umsetzen; SEC-14 ist teilweise erledigt (Caddy setzt HSTS, `nosniff`, `Referrer-Policy`, `X-Frame-Options`), offen ist die CSP; UI-13, UI-19 per ADR akzeptieren oder ins Backlog.
2. Anzeigeproblem klären: Im Desktop-Vollbild fehlen bei Roger Kraft-Material, Training nach der Arbeit und Indoor-Monate, im Handy-Format sind sie da. In der Pane (1200 und 1920 px, DB-Kopie, ohne Login) nicht reproduzierbar, Ursache unbekannt. Nächster Test: Inkognito-Fenster, sonst Element `#indoor-months` in den DevTools prüfen.
3. Prod-DB als lokale Analyse-Kopie holen (optional): zurückgestellt, Roger kopiert von Hand. Spec `docs/specs/2026-12-14-prod-db-analysekopie.md`, noch kein Code.
4. Handy: alte Icons Training/Ernährung löschen, CPC neu hinzufügen und offline testen.
5. Waage/Wellness-Sync (todo #11): am 2026-12-08 war intervals.icu-Wellness inaktiv. Aktivieren oder manuell erfassen.
6. Erholungswoche (todo #31, Rest): in Base keine planmässige Erholungswoche, obwohl die Recherche alle 3 Wochen empfiehlt; Titel nennen dort die ungekürzte Dauer.
7. Sport-Produkte (todo #30, Rest): ON-Nährwerte von der Dose eintragen, Melone-Werte prüfen.
8. Pässe-Planung (todo #9): freigegeben, benötigt die Pass-Excel-Dateien.
9. Multi-User (todo #6): eine DB mit `user_id` + Login (ADR 0001), Spec → Architect, nicht terminiert.
10. kcal aus K/F/P berechnen, low prio (todo #19).
11. Schätzen am Handy testen (eine Mahlzeit, ganzer Tag, Mahlzeit mit Geplantem): die Review-Korrekturen in PR #75 sind nicht im Browser geprüft.
12. Backlog offen: T2 Health-Endpoint, I2 Velo-Dashboard, I3 Outdoor-Etappen (`docs/BACKLOG.md`).
13. Aus dem Security-Review vom 2026-12-26 (freiwillig): Offline-Cache beim Logout leeren (`frontend/heute/sw.js`); Dependabot-Alerts einschalten; entscheiden, ob das Repo öffentlich bleibt (enthält Server-IP und Körperdaten).

## Offene Fragen / wartet auf Roger
- Zeigt das Inkognito-Fenster die Chip-Felder im Profil?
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
- CI (`.github/workflows/ci.yml`) prüft bei jedem PR alle Tests und ruff nur auf echte Fehler (`E9,F63,F7,F82`); 68 Stil-Befunde und 104 unformatierte Dateien sind bewusst offen. Lokal: `python -m pytest backend/tests` (911 grün, Venv `C:\dev\virtualenvs\cycle_pass_challenge`).
- Schätz-Platzhalter: Makro-Faktoren sind eine Annahme; kcal-Faktoren stehen in `engine/meal_estimate.py` und `frontend/ernaehrung/app.js` (Test hält sie gleich).

## Zuletzt erledigt
- 2026-12-29: Code vereinfacht (PR #85): gemeinsame Frontend-Helfer, Routen-Prüfungen, `build_plan` in `services/day_plan.py`; Verhalten unverändert
- 2026-12-29: Ladezeit (PR #84): Daten einmal pro Anfrage laden, Seiten laden parallel
- 2026-12-26: Security-Review und Fix (Session, Cookie-Pfad, Redirect, certifi/Werkzeug), PR #76, deployed (Roger)
- 2026-12-24: I4 Schätz-Platzhalter, gemergt und deployed (PR #75, Spec `docs/specs/2026-12-24-schaetz-platzhalter.md`)
- 2026-12-17: CI auf GitHub (PR #74)
- 2026-12-14: PR #71–#73 deployed (Roger): Indoor-Kürzung, Deploy-Checkliste, Fix manuelle Dauer
- 2026-12-14: Recherche Indoor-Wintertraining
- 2026-12-08: Nachaudit `docs/audits/2026-12-08-2.md` (0 High, 5 Medium, 3 Nit), PR #67–#70 deployed
