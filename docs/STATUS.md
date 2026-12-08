# Status
Aktualisiert: 2026-12-08 · Branch: main

## Jetzt gerade
App läuft produktiv unter `/cpc/` (Port 8101), zweite Instanz `/cpc2/` (8102) als Übergang (siehe ADR 0001).
Standards-Audit 2026-12-08 abgeschlossen (`docs/audits/2026-12-08.md`): 0 Blocker, 3 High, 6 Medium, 5 Nit – fast alles mobile UI.

## Nächste Schritte
1. FTP eintragen (todo #10): Ramp-Test → FTP erfassen, damit Zonen/Watt freigeschaltet werden.
2. Waage/Wellness-Sync (todo #11): intervals.icu-Wellness inaktiv → keine automatischen Check-ins. Aktivieren oder manuell erfassen.
3. Sport-Produkte (todo #30, Rest): ON-Nährwerte von der Dose eintragen, Melone-Werte prüfen.
4. Erholungswoche (todo #31, Rest): in Base keine planmässige Erholungswoche, obwohl die Recherche alle 3 Wochen empfiehlt; Titel nennen die ungekürzte Dauer.
5. Multi-User (todo #6): Zielbild eine DB mit `user_id` + Login (ADR 0001). Eigenes Feature (Spec → Architect), noch nicht terminiert.
6. kcal aus K/F/P berechnen, low prio (todo #19): fehlt kcal bei einem Eintrag → 4/9/4 kcal/g.
7. ZXing (Barcode-Scanner, `frontend/ernaehrung/app.js`) wird noch von cdn.jsdelivr.net geladen – wie `marked` lokal ablegen (gleicher Befund wie SEC-10, nicht im Audit).
8. Kapitel Pässe-Planung (todo #9): Sperre bis 1.12.2026 abgelaufen, jetzt freigegeben. Benötigt die Pass-Excel-Dateien.

## Offene Fragen / wartet auf Roger
- Priorität im Fach-Backlog: #31 Erholungswoche oder #9 Pässe-Planung?
- Audit-Nits (UI-17, UI-10, UI-08, SEC-12) umsetzen oder akzeptieren?
- 39 lokale Branches sind bereits in main gemergt – aufräumen?

## Stolpersteine (nicht vergessen)
- `docs/research/*.md` sind massgeblich und werden nie gekürzt (siehe CLAUDE.md).
- kcal-Ziel 2.480 ist final (nicht 2.550).
- Secrets in `instance/config.py` bzw. `instance2/` – nicht versioniert, nicht lesen.
- Zwift-Export: einmalig intervals.icu → Settings → Zwift → Connect nötig.
- Event-Vorbereitung: Quellenwerte in `docs/research/event-vorbereitung.md` stammen aus Zusammenfassungen, Primärquellen noch gegenprüfen.
- Service Worker (`frontend/heute/sw.js`, Cache `cpc-v1`): bei Änderungen am Caching die Cache-Version hochzählen; Logout leert den Cache.
- CLAUDE.md sagt noch „Einzelperson, kein Multi-User-System“ – gilt bis zur Umsetzung von ADR 0001.
- Nach Merge von ADR 0002: alte Homescreen-Icons Training/Ernährung löschen, CPC neu hinzufügen.
- Repo hat keine CI; Tests lokal: `python -m pytest backend/tests` (759 grün, 2026-12-08).

## Zuletzt erledigt
- 2026-12-08: Audit Medium: Deps gepinnt, marked lokal, Farbtokens, Profil-Onboarding, Offline-Lesen (SW), `services/training_calendar.py`
- 2026-12-08: Audit High UI-02/03/04: Touch-Ziele 44px, Inputs 16px, eine PWA „CPC“ (ADR 0002)
- 2026-12-08: Standards-Audit (PR #66)
- 2026-12-08: ADR 0001 Multi-User = eine DB mit Login (PR #65)
- 2026-11-30: Erholungswoche selbst starten (todo #31)
