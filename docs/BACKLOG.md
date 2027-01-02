# Backlog

## Todos
- [ ] T2 Health-Endpoint `/health` ohne Login: 200, wenn App und DB antworten, ohne Daten oder Interna (DEP-19). Voraussetzung für `deploy-app.ps1` in `server-infra` (2026-12-14)
- [ ] T3 Betriebshandbuch `docs/betrieb/` anlegen (neu im Standard deploy-server, DEP-23 bis DEP-28): Startseite und Anleitungen zu Deploy, Backup/Restore, Störungen; Änderungsprotokoll mit Caddy-Komprimierung (server-infra, 2026-12-29). Grundlage: `server-infra/docs/2-projekt-cpc.md` und `3-backup.md` (2027-01-01)
- [ ] T4 Start auf dem Handy beschleunigen: Es dauert 3–5 Sekunden, bis der Screen steht. Ursache noch offen, zuerst messen (2027-01-02)

## Ideen
- [ ] I2 Velo-Dashboard mit Trainingsdaten aus Zwift und Garmin; Datenquelle und Vorbild für die Charts: intervals.icu (2026-12-23) → [Spec](specs/2026-12-26-velo-dashboard.md), [Charts neu](specs/2026-12-28-velo-charts.md), [Fahrt-Ansicht](specs/2026-12-28-fahrt-ansicht.md); [Review](specs/2026-12-30-velo-dashboard-review.md): Etappe 1 deployed (PR #86, [Spec](specs/2026-12-30-velo-kern-bereinigen.md)), Etappe 2 deployed (PR #87, [Spec](specs/2026-12-30-velo-fortschritt.md)), Etappe 3 Verpflegung deployed (PR #88, [Spec](specs/2026-12-31-velo-verpflegung.md)), offen Etappe 4 und Durability-Test (I5)
- [ ] I3 Outdoor-Etappen planen, mit passenden Dashboards; Bezug zur Pässe-Planung (todo #9) (2026-12-23) → [Spec Pässe-Planung](specs/2027-01-02-paesse-planung.md)
- [ ] I5 Velo-Dashboard: Verpflegung (KH pro Stunde gegen Ziel, auch auf der Fahrt-Seite), danach Durability-Test (20 min frisch gegen 20 min nach 1000 kJ) (2026-12-26, angepasst 2027-01-01) → [Review](specs/2026-12-30-velo-dashboard-review.md), Etappe 3; Verpflegung deployed (PR #88, [Spec](specs/2026-12-31-velo-verpflegung.md)), offen nur der Durability-Test
- [ ] I6 Pässe eigens tracken, inkl. VAM und Gewichtseffekt (Minuten pro kg auf 1000 Hm); als Zielprofil «Berge» Teil von I9 (2026-12-26)
- [ ] I7 Ohne intervals.icu auskommen (eigene Datenquelle und Kennzahlen); nötig, falls die App öffentlich wird, Bezug zu Multi-User (todo #6). Dazu gehört: Zeit in Zonen selbst rechnen, mit den Grenzen aus `engine/cycling_zones.py` statt den Zonen-Einstellungen in intervals.icu (2026-12-26, ergänzt 2026-12-30)
- [ ] I9 Zielprofile: sportliches Ziel im Profil (z. B. Berge, lange Distanz, Zeitfahren, allgemeine Fitness), steuert Trainingsphasen und Zusatzcharts. Erst wenn ein zweites Ziel ansteht, zusammen mit Multi-User (todo #6); braucht einen Architektur-Entscheid (2026-12-30) → [Review](specs/2026-12-30-velo-dashboard-review.md), Etappe 5
- [ ] I10 Pässe-Planung Etappe 2: gefahrene Touren schön darstellen, Planung und Erreichtes auf Wunsch öffentlich zeigen; zuerst klären, was öffentlich sein darf (2027-01-02) → [Spec](specs/2027-01-02-paesse-planung.md), Etappe 2
- [ ] I11 Kraft in der Passsaison: Die einzige Einheit (Montag) ist nach jedem Wochenend-Passtag gesperrt (48 h); Ersatztag automatisch vorschlagen. Bis dahin von Hand tauschen (2027-01-02) → [Plan](specs/2027-01-02-paesse-planung-plan.md)

## Abgeschlossen
- [x] I8 Velo-Dashboard im Review nochmals anschauen: welche Charts helfen, was weg oder anders soll (2026-12-29) → [Review](specs/2026-12-30-velo-dashboard-review.md) (erledigt 2026-12-30)
- [x] I4 Ernährung: Platzhalter für Essen, das sich nicht erfassen lässt (v. a. Feiertage), in verschiedenen Stufen je nachdem, wie das Essen war (2026-12-23) → [Spec](specs/2026-12-24-schaetz-platzhalter.md) (erledigt 2026-12-24, PR #75, deployed)
- [x] T1 CI auf GitHub einrichten: Tests bei jedem PR und Push auf `main`, inkl. Starttest (DEP-15); Starttest über `create_app` in den Tests (2026-12-14) (erledigt 2026-12-17, PR #74)
- [-] I1 Dark Mode für die UI (verworfen 2026-12-14: war nur ein Test)
