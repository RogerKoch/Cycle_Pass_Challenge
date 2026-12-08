# Status
Aktualisiert: 2026-12-08 · Branch: fix/audit-nits

## Jetzt gerade
Audit 2026-12-08 abgeschlossen: High (PR #67), Medium (PR #68) gemergt; Nits im Branch `fix/audit-nits` (PR offen).
App heisst jetzt überall „CPC“ und ist eine einzige PWA (ADR 0002). Produktiv `/cpc/` (8101), Übergangsinstanz `/cpc2/` (8102).

## Nächste Schritte
1. Deploy von PR #67–#69 und Nits-PR auf den Server (über `server-infra`, nur mit Rogers OK). Danach am Handy alte Icons Training/Ernährung löschen, CPC neu hinzufügen und offline testen.
2. FTP eintragen (todo #10): Ramp-Test → FTP erfassen, damit Zonen/Watt freigeschaltet werden.
3. Waage/Wellness-Sync (todo #11): intervals.icu-Wellness inaktiv → keine automatischen Check-ins. Aktivieren oder manuell erfassen.
4. Sport-Produkte (todo #30, Rest): ON-Nährwerte von der Dose eintragen, Melone-Werte prüfen.
5. Erholungswoche (todo #31, Rest): in Base keine planmässige Erholungswoche, obwohl die Recherche alle 3 Wochen empfiehlt; Titel nennen die ungekürzte Dauer.
6. Kapitel Pässe-Planung (todo #9): freigegeben (Sperre bis 1.12.2026 abgelaufen). Benötigt die Pass-Excel-Dateien.
7. Multi-User (todo #6): Zielbild eine DB mit `user_id` + Login (ADR 0001). Eigenes Feature (Spec → Architect), noch nicht terminiert.
8. kcal aus K/F/P berechnen, low prio (todo #19): fehlt kcal bei einem Eintrag → 4/9/4 kcal/g.

## Offene Fragen / wartet auf Roger
- Nits-PR mergen, danach Deploy (#67–#69 + Nits) freigeben.
- Priorität im Fach-Backlog: #31 Erholungswoche oder #9 Pässe-Planung?
- 13 lokale Branches vom 2026-12-08 sind gemergt und noch da (die 29 älteren wurden am 2026-12-08 gelöscht) – später löschen?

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
- Repo hat keine CI; Tests lokal: `python -m pytest backend/tests` (761 grün, 2026-12-08).

## Zuletzt erledigt
- 2026-12-08: Audit-Nits: SEC-12 `force=True` entfernt (JSON nur noch mit `application/json`), UI-17 `aria-label`s; UI-10 und UI-20 im Audit akzeptiert
- 2026-12-08: ZXing (Barcode-Scanner) lokal unter `frontend/shared/vendor/`, keine CDN-Skripte mehr
- 2026-12-08: Audit Medium (PR #68): Deps gepinnt, marked lokal, Farbtokens, Profil-Onboarding, Offline-Lesen (SW), `services/training_calendar.py`
- 2026-12-08: Audit High (PR #67): Touch-Ziele 44px, Inputs 16px, eine PWA, Umbenennung PassForm → CPC (ADR 0002)
- 2026-12-08: Standards-Audit (PR #66)
- 2026-12-08: ADR 0001 Multi-User = eine DB mit Login (PR #65)
