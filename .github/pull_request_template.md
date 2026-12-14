## Was und warum

-

## Daten-Auswirkung in Prod

Details: `docs/architecture.md` → „Daten-Auswirkung bei Änderungen (Deploy)“. Jede Zeile beantworten, „nein“ ist eine Antwort.

| | Frage | Antwort / nötiger Schritt |
|---|---|---|
| a | Schema: neue Tabelle/Spalte? Reicht `create_all` bzw. `_ADDED_COLUMNS`? (Umbenennen/Typ/Löschen → Script) | |
| b | Gespeicherte, abgeleitete Daten betroffen (z. B. Slots in `training_days`)? Replan oder Datenscript, vorher `backup-db`? | |
| c | intervals.icu: ändern sich die Workouts der nächsten 7 Tage? Push abwarten (stündlich) oder Sync-Button | |

Daten-Schritte laufen als Code auf der Prod-DB, nie lokale DB nach Prod kopieren.

## Tests

- [ ] `python -m pytest backend/tests`
