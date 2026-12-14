# Status
Aktualisiert: 2026-12-14 · Branch: main

## Jetzt gerade
Indoor-Kürzung (PR #71) und Deploy-Checkliste „Daten-Auswirkung“ (PR #72) sind gemergt. Ein Deploy auf Prod ist **nicht bestätigt**.
Offen ist ein Anzeigeproblem: Roger sieht im Profil unter „Training“ die Chip-Felder im Desktop-Vollbild nicht (siehe unten).

## Nächste Schritte
1. Anzeigeproblem klären: Im Desktop-Vollbild fehlen bei Roger Kraft-Material, Training nach der Arbeit und Indoor-Monate, im Handy-Format sind sie da. In der Pane (1200 und 1920 px, DB-Kopie, ohne Login) nicht reproduzierbar, Ursache unbekannt. Nächster Test: Inkognito-Fenster, sonst Element `#indoor-months` in den DevTools prüfen.
2. PR #71/#72 deployen (Roger, `server-infra`). Zwift-Workouts folgen über den stündlichen Job, sofort per „Mit intervals.icu abgleichen“. Spalte `indoor_months` kommt beim Start automatisch (Default Okt–März).
3. Prod-DB als lokale Analyse-Kopie holen (optional): zurückgestellt, Roger kopiert von Hand. Spec `docs/specs/2026-12-14-prod-db-analysekopie.md`, noch kein Code.
4. Handy: alte Icons Training/Ernährung löschen, CPC neu hinzufügen und offline testen.
5. Waage/Wellness-Sync (todo #11): am 2026-12-08 war intervals.icu-Wellness inaktiv. Aktivieren oder manuell erfassen.
6. Erholungswoche (todo #31, Rest): in Base keine planmässige Erholungswoche, obwohl die Recherche alle 3 Wochen empfiehlt; Titel nennen dort die ungekürzte Dauer.
7. Slot-Auswahl „Einheit wechseln“ zeigt in Indoor-Monaten noch die Outdoor-Dauer (`_slot_options`, Review-Befund aus PR #71).
8. Sport-Produkte (todo #30, Rest): ON-Nährwerte von der Dose eintragen, Melone-Werte prüfen.
9. Pässe-Planung (todo #9): freigegeben, benötigt die Pass-Excel-Dateien.
10. Multi-User (todo #6): eine DB mit `user_id` + Login (ADR 0001), Spec → Architect, nicht terminiert.
11. kcal aus K/F/P berechnen, low prio (todo #19).

## Offene Fragen / wartet auf Roger
- Zeigt das Inkognito-Fenster die Chip-Felder im Profil?
- Build 2 W3–4: auch indoor rund 8,4 h/Woche, Budget ist 6–8 h. So lassen oder kürzen?
- Priorität im Fach-Backlog: #31 Erholungswoche oder #9 Pässe-Planung?

## Stolpersteine (nicht vergessen)
- Lokale DB ≠ Prod. Auswertungen auf der lokalen `alpenpaesse.db` zeigen nicht zwingend Rogers echten Plan. DB nur Prod → lokal, nie zurück (`docs/architecture.md`).
- Formatter-Hook formatiert `.py` nach Edit/Write auf 88 Zeichen um, das Repo nutzt ca. 120 und hat keine Formatter-Konfiguration. Diff vor dem Commit prüfen.
- Indoor-Kürzung: gilt ab 120 min in allen Phasen; eine manuelle Dauer am Tag geht vor. Quelle `docs/research/indoor-wintertraining.md` (Coaching-Praxis, Studienzahlen nur aus Abstracts).
- `docs/research/*.md` sind massgeblich und werden nie gekürzt. kcal-Ziel 2.480 ist final (nicht 2.550).
- Secrets in `instance/config.py` bzw. `instance2/` – nicht versioniert, nicht lesen.
- Service Worker (`frontend/heute/sw.js`, Cache `cpc-v1`): Bei Änderungen am Caching die Version hochzählen.
- DB-Logik nach `backend/services/` (nicht in Routen oder `engine/`). Seiten-CSS ohne Hex/rgb, Farben nur als Token in `shared.css`.
- Browser-Prüfung in der Pane: temporäre Launch-Config mit leerem `CPC_INSTANCE_DIR` und DB-Kopie, Port 5059 (5060 nicht freigegeben), danach zurücksetzen.
- Zwift-Export: einmalig intervals.icu → Settings → Zwift → Connect nötig.
- `docs/research/event-vorbereitung.md`: Werte aus Zusammenfassungen, Primärquellen noch gegenprüfen.
- Keine CI; Tests lokal: `python -m pytest backend/tests` (769 grün, 2026-12-14, vor dem Merge von #71).

## Zuletzt erledigt
- 2026-12-14: Indoor-Kürzung −25 % mit Indoor-Monaten im Profil (PR #71, Spec `docs/specs/2026-12-14-indoor-kuerzung.md`)
- 2026-12-14: Daten-Auswirkung in `architecture.md`/`CLAUDE.md` und PR-Vorlage (PR #72)
- 2026-12-14: Recherche Indoor-Wintertraining
- 2026-12-08: Nachaudit `docs/audits/2026-12-08-2.md` (0 High, 5 Medium, 3 Nit)
- 2026-12-08: PR #67–#70 deployed (Roger)
