# Backlog

## Todos
- [ ] T2 Health-Endpoint `/health` ohne Login: 200, wenn App und DB antworten, ohne Daten oder Interna (DEP-19). Voraussetzung für `deploy-app.ps1` in `server-infra` (2026-12-14)

## Ideen
- [ ] I2 Velo-Dashboard mit Trainingsdaten aus Zwift und Garmin; Datenquelle und Vorbild für die Charts: intervals.icu (2026-12-23)
- [ ] I3 Outdoor-Etappen planen, mit passenden Dashboards; Bezug zur Pässe-Planung (todo #9) (2026-12-23)

## Abgeschlossen
- [x] I4 Ernährung: Platzhalter für Essen, das sich nicht erfassen lässt (v. a. Feiertage), in verschiedenen Stufen je nachdem, wie das Essen war (2026-12-23) → [Spec](specs/2026-12-24-schaetz-platzhalter.md) (erledigt 2026-12-24, PR #75, deployed)
- [x] T1 CI auf GitHub einrichten: Tests bei jedem PR und Push auf `main`, inkl. Starttest (DEP-15); Starttest über `create_app` in den Tests (2026-12-14) (erledigt 2026-12-17, PR #74)
- [-] I1 Dark Mode für die UI (verworfen 2026-12-14: war nur ein Test)
