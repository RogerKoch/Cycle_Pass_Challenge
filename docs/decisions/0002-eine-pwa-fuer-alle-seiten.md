# 0002 – Eine installierbare App (PWA) für alle Seiten
Datum: 2026-12-08 · Status: Akzeptiert

## Kontext
Bisher hatten nur Training und Ernährung je ein eigenes Web-App-Manifest (`scope` = Unterordner). Auf dem
Homescreen entstanden zwei getrennte Apps, die Startseite Heute war nicht installierbar, und aus einer
installierten Teil-App heraus lagen die anderen Seiten ausserhalb ihres `scope` (Audit 2026-12-08, UI-04).

## Entscheid
PassForm ist **eine** App mit Unterbereichen (Heute, Training, Ernährung, Check-in, Profil, Hilfe). Es gibt
genau ein Manifest im App-Root (`frontend/heute/manifest.webmanifest`, ausgeliefert als
`/manifest.webmanifest`, `start_url`/`scope` = `./`), das jede Seite verlinkt. Start ist immer Heute.

## Verworfene Alternativen
- Ein Manifest pro Bereich (bisher) – mehrere Homescreen-Icons, Navigation zwischen Bereichen verlässt
  die installierte App.
- Manifest nur auf Heute – Installation wäre nur von der Startseite aus möglich.

## Konsequenzen
- Die alten Icons „Training“ und „Ernährung“ auf dem Homescreen einmal löschen und PassForm neu
  hinzufügen.
- Login-Ausnahme für Manifest/Icon gilt nur noch für die Root-Dateien (`backend/auth.py`, Endpoint `static`).
- Relative Pfade (`./`, `../`) halten die App unter jedem Präfix lauffähig (`/cpc/`, `/cpc2/`).
