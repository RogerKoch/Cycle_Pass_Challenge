# Status
Aktualisiert: 2026-12-08 · Branch: main

## Jetzt gerade
App läuft produktiv auf dem Server unter `/cpc/` (Port 8101), zweite Instanz `/cpc2/` (8102) vorbereitet.
UI-Überarbeitung (Mobile Heute/Profil, PR #56–#62) abgeschlossen. Backlog übernommen aus `docs/todo.md` (Stand 2026-10-13, ergänzt bis 2026-11-30).

## Nächste Schritte
1. FTP eintragen (todo #10): Ramp-Test → FTP erfassen, damit Zonen/Watt freigeschaltet werden.
2. Waage/Wellness-Sync (todo #11): intervals.icu-Wellness inaktiv → keine automatischen Check-ins. Aktivieren oder manuell erfassen.
3. Sport-Produkte (todo #30, Rest): ON-Nährwerte von der Dose eintragen, Melone-Werte prüfen.
4. Erholungswoche (todo #31, Rest): in Base keine planmässige Erholungswoche, obwohl die Recherche alle 3 Wochen empfiehlt; Titel nennen die ungekürzte Dauer.
5. kcal aus K/F/P berechnen, low prio (todo #19): fehlt kcal bei einem Eintrag → 4/9/4 kcal/g aus Kohlenhydraten/Fett/Protein.
6. Kapitel Pässe-Planung (todo #9): **nicht vor 1.12.2026**, ausser explizit angefragt. Benötigt die Pass-Excel-Dateien.

## Offene Fragen / wartet auf Roger
- `docs/todo.md` entfernen? Inhalt steht jetzt hier (erledigte Punkte siehe Git-Historie von `docs/todo.md`).
- Mehrere User (todo #6): entschieden als eigene Instanz pro User (eigene DB/Passwort/Pfad, gleicher Code); Server-Setup pro neuem User. Als ADR in `docs/decisions/` festhalten?

## Stolpersteine (nicht vergessen)
- `docs/research/*.md` sind massgeblich und werden nie gekürzt (siehe CLAUDE.md).
- kcal-Ziel 2.480 ist final (nicht 2.550).
- Secrets in `instance/config.py` bzw. `instance2/` – nicht versioniert, nicht lesen.
- Zwift-Export: einmalig intervals.icu → Settings → Zwift → Connect nötig.
- Event-Vorbereitung: Quellenwerte in `docs/research/event-vorbereitung.md` stammen aus Zusammenfassungen, Primärquellen noch gegenprüfen.

## Zuletzt erledigt
- 2026-12-08: Repo mit kogu-core onboarded
- 2026-11-30: Erholungswoche selbst starten (todo #31)
- 2026-11-05: Sport-Produkte in DB + Vorschläge (todo #30)
- 2026-11-01: Ernährungs-Tagesablauf + Wochenanalyse (todo #29)
