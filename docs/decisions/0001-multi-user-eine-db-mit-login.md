# 0001 – Mehrere User: eine DB mit User-Login statt Instanz pro User
Datum: 2026-12-08 · Status: Akzeptiert

## Kontext
Die App ist als Einzelperson-App gebaut (ein Passwort, Session-Cookie). Für eine zweite Person wurde
eine separate Instanz eingerichtet (`/cpc2/`, Port 8102, eigene `CPC_INSTANCE_DIR`/`CPC_DB_PATH`,
geteilte `shared_foods.db`). Das skaliert schlecht: pro User eigener Pfad, Prozess, Config und
Server-Setup.

## Entscheid
Langfristiges Zielbild: **eine** Instanz, **eine** URL, **eine** DB. Alle personenbezogenen Tabellen
erhalten `user_id`; ein Login (Benutzername + Passwort) identifiziert den User, die Session trägt die
`user_id`, und alle Abfragen werden darauf gefiltert. Die Instanz-pro-User-Lösung bleibt nur als
Übergang bis zur Migration.

## Verworfene Alternativen
- Eigene Instanz pro User (heutiger Stand) – eigene URL/Port/Prozess/Config pro Person, Setup-Aufwand
  wächst linear, Updates müssen in jede Instanz.
- Ein Login, das auf getrennte DB-Dateien pro User routet – zwar eine URL, aber weiterhin n DBs
  (Migrationen, Backups, Schema-Drift pro Datei); gewünscht ist eine user-fähige DB.

## Konsequenzen
- Neue Tabelle `users` (Login-Name, Passwort-Hash, ggf. intervals.icu-Key pro User statt in
  `instance/config.py`).
- `user_id` in allen personenbezogenen Tabellen (Profil, Check-ins, Tagebuch, Trainings, Pläne …);
  geteilte Stammdaten (`foods`, `meal_templates`) bleiben ohne `user_id`.
- Jede Query/API-Route muss nach `user_id` filtern – Tests für Datentrennung zwischen Usern nötig.
- Migration: bestehende Daten aus `/cpc/` und `/cpc2/` in die gemeinsame DB überführen, danach zweite
  Instanz abbauen.
- Admin-Funktionen (z.B. `/api/admin/reset`) dürfen nur die Daten des eingeloggten Users betreffen.
- Umsetzung ist ein eigenes Feature (Spec → Architect), noch nicht terminiert.
