# Status
Aktualisiert: 2026-12-08 · Branch: main

## Jetzt gerade
Audit 2026-12-08: High (PR #67) und Medium (PR #68) erledigt und in main gemergt. Offen sind nur noch die Nits.
App heisst jetzt überall „CPC“ und ist eine einzige PWA (ADR 0002). Produktiv `/cpc/` (8101), Übergangsinstanz `/cpc2/` (8102).

## Nächste Schritte
1. Deploy von PR #67 und #68 auf den Server (über `server-infra`, nur mit Rogers OK). Danach am Handy alte Icons Training/Ernährung löschen, CPC neu hinzufügen und offline testen.
2. ZXing (Barcode-Scanner, `frontend/ernaehrung/app.js`) lädt noch von cdn.jsdelivr.net → wie `marked` nach `frontend/shared/vendor/` (gleiche Art wie SEC-10).
3. FTP eintragen (todo #10): Ramp-Test → FTP erfassen, damit Zonen/Watt freigeschaltet werden.
4. Waage/Wellness-Sync (todo #11): intervals.icu-Wellness inaktiv → keine automatischen Check-ins. Aktivieren oder manuell erfassen.
5. Sport-Produkte (todo #30, Rest): ON-Nährwerte von der Dose eintragen, Melone-Werte prüfen.
6. Erholungswoche (todo #31, Rest): in Base keine planmässige Erholungswoche, obwohl die Recherche alle 3 Wochen empfiehlt; Titel nennen die ungekürzte Dauer.
7. Kapitel Pässe-Planung (todo #9): freigegeben (Sperre bis 1.12.2026 abgelaufen). Benötigt die Pass-Excel-Dateien.
8. Multi-User (todo #6): Zielbild eine DB mit `user_id` + Login (ADR 0001). Eigenes Feature (Spec → Architect), noch nicht terminiert.
9. kcal aus K/F/P berechnen, low prio (todo #19): fehlt kcal bei einem Eintrag → 4/9/4 kcal/g.

## Offene Fragen / wartet auf Roger
- Ist PR #67/#68 schon deployed? Falls nein: Deploy freigeben.
- Priorität im Fach-Backlog: #31 Erholungswoche oder #9 Pässe-Planung?
- Audit-Nits UI-17 (Labels), UI-10 (404 im Leerzustand), SEC-12 (`get_json(force=True)`) umsetzen oder akzeptieren? UI-08 ist mit PR #68 erledigt.
- 41 lokale Branches sind bereits in main gemergt – aufräumen?

## Stolpersteine (nicht vergessen)
- `docs/research/*.md` sind massgeblich und werden nie gekürzt (siehe CLAUDE.md).
- kcal-Ziel 2.480 ist final (nicht 2.550).
- Secrets in `instance/config.py` bzw. `instance2/` – nicht versioniert, nicht lesen.
- Service Worker (`frontend/heute/sw.js`, Cache `cpc-v1`): Bei Änderungen am Caching die Cache-Version hochzählen. Logout leert den Cache. Offline nur lesen, was vorher online geöffnet wurde.
- Neue DB-Logik gehört nach `backend/services/` (nicht in Routen, nicht in `engine/`; dort keine Flask-/DB-Imports).
- Seiten-CSS ohne Hex/rgb – Farben nur als Token in `frontend/shared/shared.css` (Test erzwingt das).
- Browser-Prüfung lokal: Login ist aktiv. Für die Pane eine temporäre Launch-Config mit leerem `CPC_INSTANCE_DIR` und DB-Kopie im Scratchpad anlegen und danach zurücksetzen. Port 5059 ist in der Pane freigegeben, 5060 nicht.
- Zwift-Export: einmalig intervals.icu → Settings → Zwift → Connect nötig.
- Event-Vorbereitung: Quellenwerte in `docs/research/event-vorbereitung.md` stammen aus Zusammenfassungen, Primärquellen noch gegenprüfen.
- CLAUDE.md sagt noch „Einzelperson, kein Multi-User-System“ – gilt bis zur Umsetzung von ADR 0001.
- Repo hat keine CI; Tests lokal: `python -m pytest backend/tests` (759 grün, 2026-12-08).

## Zuletzt erledigt
- 2026-12-08: Audit Medium (PR #68): Deps gepinnt, marked lokal, Farbtokens, Profil-Onboarding, Offline-Lesen (SW), `services/training_calendar.py`
- 2026-12-08: Audit High (PR #67): Touch-Ziele 44px, Inputs 16px, eine PWA, Umbenennung PassForm → CPC (ADR 0002)
- 2026-12-08: Standards-Audit (PR #66)
- 2026-12-08: ADR 0001 Multi-User = eine DB mit Login (PR #65)
- 2026-11-30: Erholungswoche selbst starten (todo #31)
