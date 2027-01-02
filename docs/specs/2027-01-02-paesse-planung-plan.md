# Umsetzungsplan Pässe-Planung
Stand: 2027-01-02 · Spec: [Pässe-Planung](2027-01-02-paesse-planung.md) · Status: von Roger freigegeben (2027-01-02)

**[A]** = Annahme des Plans, nicht aus der Spec.

## Grundidee
- Zwei JSON-Dateien im Repo (Pässe, Tourenkatalog) und fünf neue Tabellen. Keine bestehende Tabelle ändert sich.
- Der Radtag führt, das Event ist sein Abbild. Verknüpfte Events sind auf der Event-API gesperrt (409), es gibt nur einen Schreibweg.

## Daten
- `data/passes.json`: 199 Einträge mit `key` (fester Slug), `name, elevation_m, region, kind (pass|sackgasse), url_paesse_info, url_quaeldich`. Einmalig aus der Excel erzeugt. Die Excel selbst kommt nicht ins öffentliche Repo (Metadaten).
- `data/pass_tours.json`: Katalog, siehe unten.

| Tabelle | Felder |
|---|---|
| `pass_goals` | `pass_key` PK, `created_at` |
| `custom_passes` | `id, name, elevation_m, region, kind`; Schlüssel nach aussen `eigen-<id>` |
| `pass_tours` (Radtag oder Block) | `id, name, catalog_key` (null = eigener), `modified, start_date, priority` (Default C), `drive_minutes, note, ridden_at, created_at` |
| `pass_tour_days` (1–2 je Tour) | `id, tour_id, position, start_place, km, elevation_m, minutes, event_id` (null, unique) |
| `pass_tour_passes` | `id, tour_day_id, position, pass_key, ridden` |

- Passstatus wird abgeleitet: gefahren vor geplant vor Ziel vor offen. Das Ziel bleibt nach der Fahrt stehen, sonst stimmt «8 / 52» nicht.
- Katalogwerte werden beim Übernehmen kopiert; ein korrigierter Katalog ändert bestehende Radtage nicht.
- **Prod-DB:** `create_all()` legt neue Tabellen an, kein Datenscript, kein Replan. Die drei Tour-Tabellen in PR 2 gleich vollständig anlegen. `_RESET_ORDER` in `admin_routes.py` ergänzen, Kinder zuerst. Löschen über ORM-Cascade.

## Katalogformat
```json
{
  "pass_openings": {"sustenpass": {"from": "06-15", "to": "10-31", "source": "https://..."}},
  "tours": [{
    "key": "susten-grimsel-furka", "name": "Susten, Grimsel, Furka", "start_place": "Andermatt",
    "passes": ["sustenpass", "grimselpass", "furkapass"], "km": 120, "elevation_m": 3570,
    "note": null, "sources": ["https://..."], "checked_on": "2027-01-02", "approved": false
  }],
  "blocks": [{"key": "beispiel", "name": "Beispiel", "tours": ["tour-tag-1", "tour-tag-2"], "overnight_place": "Ort"}]
}
```
- Öffnung pro Pass statt pro Tour (Abweichung von Spec B): So warnt die App auch bei eigenen Radtagen.
- Die App nutzt nur Touren mit `approved: true`.
- Validierung als Test über die echte Datei: eindeutige Schlüssel, bekannte Pässe ohne Doppelte, km > 0, Hm 1–4500, Dauer 30–900 min, mindestens eine `https`-Quelle, gültige Daten, Block = zwei vorhandene Touren. Start ist ein öffentlicher Ort, Start und Ziel sind gleich.

## Vorschläge (`backend/engine/pass_planning.py`, ohne DB)
**Geschützt:** angepasst, mit Datum, gefahren oder eigener Radtag. Alle anderen sind frei. Name, Pässe, Start, km, Hm, Dauer, Autofahrzeit und Notiz gelten als Anpassung.

1. Offene Ziele = Ziele ohne gefahrene und ohne solche in geschützten Touren.
2. Wiederholt die Tour mit den meisten neuen Zielen wählen; Gleichstand: weniger andere Pässe, weniger Hm, dann Schlüssel.
3. Überflüssige Touren streichen.
4. Sind beide Touren eines Katalog-Blocks gewählt, zum Block zusammenlegen.
5. Rest = «Noch ohne Tour».

Das garantiert nicht das Minimum, bleibt bei 30–40 Touren aber nachvollziehbar. Erstvorschlag und «Offene neu vorschlagen» sind derselbe Ablauf: GET liefert die Vorschau und schreibt nichts; POST rechnet neu und antwortet bei Abweichung mit 409.

**Pass nachträglich:** freie Tour durch eine Katalog-Tour mit allen alten Zielen und dem neuen Pass ersetzen, Katalog-Tour, eigener Radtag, später.

## Dauer
Minuten = 2 × km + Hm ÷ 20, auf 5 min gerundet, 30–900. Susten–Grimsel–Furka mit 120 km und 3500 Hm: 415 min (6:55 h), reine Fahrzeit [A]. Nach 2–3 echten Passtagen nachstellen.

## API

| Endpunkt | Zweck |
|---|---|
| `GET /api/passes` | Pässe mit Status, Touren, Übersicht, ohne Tour |
| `PUT /api/passes/<key>/goal`, `GET …/options` | Ziel setzen oder abwählen, Möglichkeiten zum Einplanen |
| `POST /api/passes`, `DELETE /api/passes/<key>` | eigener Pass |
| `GET`/`POST /api/tours/proposal` | Vorschau, übernehmen |
| `POST /api/tours`, `PUT`/`DELETE /api/tours/<id>` | Radtag anlegen, ändern, löschen |
| `PUT /api/tours/<id>/date` | Datum und Priorität, liefert Warnungen |
| `POST`/`DELETE /api/tours/<id>/ridden` | bestätigen, zurücknehmen |

**Neu:** `backend/models/passes.py`, `backend/engine/pass_planning.py`, `backend/api/pass_routes.py`, `backend/services/pass_catalog.py`, `backend/services/pass_tours.py`, `frontend/passuebersicht/`.
**Geändert:** `backend/app.py`, `admin_routes.py`, `event_routes.py`, `frontend/shared/nav.js`, `frontend/training/app.js`, `frontend/hilfe/inhalt.md`, `docs/architecture.md`, `test_shell.py`.

## Gleichlauf Radtag und Event
- Eine Funktion `sync_events(tour)` in derselben Transaktion: Datum setzen legt an, Verschieben und Ändern aktualisiert, Entfernen und Löschen löscht.
- Trainingsseite: Countdown bleibt, statt «Löschen» ein Link zur Pässe-Seite.
- Zwei Radtage am selben Datum: 409 [A]. Anderes Event am selben Tag: nur Warnung.
- Gefahrene Tour ändern: zuerst Bestätigung zurücknehmen. Blocktag ohne gefahrenen Pass: sein Event wird gelöscht, sonst rechnet die App ihn als Fahrt.
- intervals.icu: kein neuer Code; Opener und Taper gehen wie heute mit dem stündlichen Job raus.

## Event-Logik bei Passtagen
Am 2027-01-02 mit dem echten Code nachgerechnet (Touren 7 h, Priorität C).
- **2-Tages-Block:** funktioniert ohne Änderung, Tag 2 ist Tour.
- **Jeden Samstag ein Passtag**, drei Schwächen:
  1. Der Gewichtstrend ignoriert T-3 bis R+3, also jeden Tag der Saison. Vorschlag: bei C-Touren nur T-1 bis R+1.
  2. Bei gleichem Abstand gewinnt das kommende Event. Sonntag und Donnerstag gefahren: Dienstag gilt als T-2 statt als Erholung. Vorschlag: Erholung gewinnt, wenn das kommende Event Priorität C hat und mindestens 2 Tage weg ist.
  3. Die einzige Krafteinheit (Montag) ist nach jedem Wochenend-Passtag gesperrt. Vorschlag: Backlog, bis dahin von Hand tauschen.

## Etappen

| PR | Inhalt | Prüfung |
|---|---|---|
| 1 Passliste | `passes.json`, Ziele, eigener Pass, Seite, Suche und Filter, Navigation, Reset | 199 Einträge (182/17), Status, Reset; Screenshot 375 px |
| 2 Katalog und Vorschlag | Loader, Validierung, Engine, Tour-Tabellen, Vorschau | jedes Ziel abgedeckt oder «ohne Tour»; GET schreibt nichts; nicht freigegebene Touren fehlen |
| 3 Anpassen, nachträglich | Bearbeiten, eigener Radtag, löschen, Möglichkeiten, Ziel abwählen | geschützte Touren bleiben unverändert |
| 4 Termin | `sync_events`, Sperre, Warnungen, Trainingsseite, Korrekturen der Event-Logik | kein verwaistes Event; Blocktag 2 = Tour; Abstände 4, 6, 7 Tage |
| 5 Gefahren, Übersicht | Bestätigen, zurücknehmen, «nicht gefahren», Kennzahlen | abgewählte bleiben Ziel; doppelt gefahren zählt einmal |

Nach jedem PR `code-reviewer`, bei PR 1 und 4 auch `security-reviewer`. Der Katalog läuft parallel; PR 2 entsteht mit einem Test-Katalog.

## Ergänzungen zur Spec [A]
- Datum wieder entfernen und «Nicht gefahren» (z. B. Schlechtwetter) machen den Radtag wieder offen.
- Andere Pässe einer Katalog-Tour werden nicht automatisch Ziel.
- Unverändert übernommene Katalog-Touren ohne Datum können beim Neuvorschlag ersetzt werden; die Vorschau zeigt es.

## ADR-Entwürfe (bei Umsetzung von PR 4)
- **0003 Radtag führt, Event ist abgeleitet.** Verworfen: Abgleich in beide Richtungen; Radtage ohne Event-Zeile zur Lesezeit.
- **0004 Event-Logik bei Serien von C-Touren** (Schwächen 1 und 2). A- und B-Events bleiben unverändert.

## Entscheide (Roger, 2027-01-02)
1. Hin-und-zurück-Strecken sind im Katalog zugelassen.
2. Die Korrekturen an der Event-Logik (ADR 0004) kommen mit PR 4, nur für Priorität C.
3. Kraft in der Passsaison: Backlog I11.
4. «Pässe» steht am Handy unter «Mehr».
