"""Import von Aktivitaeten und Wellness-Daten aus intervals.icu (buendelt die Garmin-Daten).

API: https://intervals.icu/api/v1/docs – HTTP Basic mit Username "API_KEY" und dem persoenlichen
Key als Passwort, Athlet "0" = eigener Account. Der Key steht nur in instance/config.py
(INTERVALS_ICU_API_KEY) und wird weder geloggt noch ans Frontend gegeben.
"""

import logging
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone

import requests
from flask import current_app
from sqlalchemy.exc import SQLAlchemyError

from backend.engine.cycling_sessions import CyclingSession
from backend.engine.imported_training import ActivityRecord
from backend.engine.zwo_export import session_to_zwo
from backend.extensions import db
from backend.integrations.numbers import finite_number as _number
from backend.models.checkins import Checkin
from backend.models.ftp_tests import FtpTest
from backend.models.intervals import IcuActivity, IcuRideDetail, IcuWellness, IntegrationState

logger = logging.getLogger(__name__)

BASE_URL = "https://intervals.icu/api/v1"
TIMEOUT_S = 20
SYNC_WINDOW_DAYS = 14
HISTORY_DAYS = 365  # Nachimport: so weit zurueck
HISTORY_CHUNK_DAYS = 90
STATE_HISTORY_LOADED = "history_loaded_at"
# Felder, die erst das Velo-Dashboard braucht; nur diese fuellt der Nachimport in Sync-Zeilen nach
DASHBOARD_FIELDS = (
    "trainer", "decoupling", "power_hr_z2", "power_hr_z2_mins", "elevation_gain", "zone_secs", "hr_zone_secs",
)
ZONES = 7
STREAM_TYPES = ("time", "watts", "heartrate", "cadence", "altitude", "latlng")
CURVE_SECONDS = (5, 15, 60, 300, 1200, 3600, 7200)  # Dauern der Leistungskurve
ACTIVITY_COLUMNS = (
    "day", "type", "name", "moving_seconds", "joules", "calories", "training_load",
    "avg_watts", "weighted_watts", "avg_hr", "intensity", *DASHBOARD_FIELDS,
)
STALE_AFTER = timedelta(minutes=30)
STATE_LAST_SYNC = "last_sync"
STATE_LAST_ERROR = "last_error"
STATE_LAST_PUSH_ERROR = "last_push_error"
STATE_ICU_FTP = "icu_ftp"  # zuletzt gesehener FTP aus den intervals.icu-Sport-Settings
RIDE_TYPES = {"Ride", "VirtualRide"}
EXTERNAL_ID_PREFIX = "cpc-"  # markiert die von der App angelegten Workouts
ACTIVITY_FIELDS = (
    "id,start_date_local,type,name,moving_time,icu_joules,calories,icu_training_load,"
    "icu_average_watts,icu_weighted_avg_watts,average_heartrate,icu_intensity,"
    "trainer,decoupling,icu_power_hr_z2,icu_power_hr_z2_mins,source,"
    "total_elevation_gain,icu_zone_times,icu_hr_zone_times"
)


class IcuError(Exception):
    """intervals.icu nicht erreichbar, Key ungueltig oder unerwartete Antwort."""


@dataclass
class WellnessRecord:
    """Wellness-Werte eines Tages (metrisch, wie von intervals.icu geliefert)."""

    day: date
    resting_hr: float | None = None
    hrv: float | None = None
    weight_kg: float | None = None
    body_fat_pct: float | None = None
    sleep_secs: int | None = None
    sleep_score: float | None = None
    ctl: float | None = None  # Fitness
    atl: float | None = None  # Ermuedung


@dataclass
class BackfillResult:
    """Ergebnis eines Nachimports."""

    activities_added: int = 0
    activities_updated: int = 0
    activities_removed: int = 0
    wellness_days: int = 0


@dataclass
class SyncResult:
    """Ergebnis eines Syncs."""

    activities: int = 0
    activities_removed: int = 0
    wellness_days: int = 0
    checkins_created: int = 0
    checkins_updated: int = 0
    ftp_updated: bool = False
    ftp_watts: int | None = None  # neuer FTP, wenn ftp_updated
    notes: list[str] = field(default_factory=list)


@dataclass
class PushResult:
    """Ergebnis eines Workout-Pushs."""

    upserted: int = 0
    deleted: int = 0


def _zone_list(seconds: list[float | None]) -> list[int] | None:
    """Sekunden auf genau ZONES Eintraege (hoehere Zonen zaehlen zur letzten); None ohne Werte."""
    values = [int(s or 0) for s in seconds]
    if not any(values):
        return None
    values += [0] * (ZONES - len(values))
    return values[: ZONES - 1] + [sum(values[ZONES - 1 :])]


def parse_power_zones(rows: object) -> list[int] | None:
    """`icu_zone_times` ([{id: "Z1", secs}, ...]); Sweet Spot ("SS") liegt quer zu Z3/Z4 und zaehlt nicht."""
    if not isinstance(rows, list):
        return None
    by_id = {r.get("id"): _number(r.get("secs")) for r in rows if isinstance(r, dict)}
    numbers = [int(k[1:]) for k in by_id if isinstance(k, str) and k[:1] == "Z" and k[1:].isdecimal()]
    return _zone_list([by_id.get(f"Z{n}") for n in range(1, max(numbers, default=0) + 1)])


def parse_hr_zones(rows: object) -> list[int] | None:
    """`icu_hr_zone_times` (Sekunden je Zone)."""
    return _zone_list([_number(v) for v in rows]) if isinstance(rows, list) else None


def parse_power_curves(body: object) -> dict[str, dict[int, float]]:
    """Antwort von `power-curves`: je Kurven-ID die Watt fuer die Dauern in CURVE_SECONDS."""
    curves = body.get("list") if isinstance(body, dict) else None
    if not isinstance(curves, list):
        raise IcuError("unerwartete Antwort von intervals.icu")
    result = {}
    for curve in curves:
        if not isinstance(curve, dict):
            continue
        secs, values = curve.get("secs"), curve.get("values")
        if not isinstance(secs, list) or not isinstance(values, list):
            continue
        pairs = {_number(s): _number(v) for s, v in zip(secs, values)}
        result[str(curve.get("id"))] = {s: pairs[s] for s in CURVE_SECONDS if pairs.get(s)}
    return result


def parse_streams(body: object) -> dict[str, list]:
    """Antwort von `streams`: je Messgroesse eine Liste; `latlng` wird zu `lat` und `lng`."""
    if not isinstance(body, list):
        raise IcuError("unerwartete Antwort von intervals.icu")
    result = {}
    for stream in body:
        if not isinstance(stream, dict) or not isinstance(stream.get("data"), list):
            continue
        kind = stream.get("type")
        if kind == "latlng" and isinstance(stream.get("data2"), list):
            result["lat"] = [_number(v) for v in stream["data"]]
            result["lng"] = [_number(v) for v in stream["data2"]]
        elif kind in STREAM_TYPES and kind != "latlng":
            result[kind] = [_number(v) for v in stream["data"]]
    return result


def parse_zone_limits(body: object) -> dict[str, list[int]]:
    """Obergrenzen der Zonen einer Aktivitaet: Leistung in Watt (aus % der FTP), Puls in Schlaegen."""
    row = body[0] if isinstance(body, list) and body else body
    if not isinstance(row, dict):
        raise IcuError("unerwartete Antwort von intervals.icu")
    result = {}
    ftp, power, hr = _number(row.get("icu_ftp")), row.get("icu_power_zones"), row.get("icu_hr_zones")
    if ftp and isinstance(power, list):
        result["power"] = [round(ftp * p / 100) for p in map(_number, power) if p is not None]
    if isinstance(hr, list):
        result["hr"] = [int(v) for v in map(_number, hr) if v is not None]
    return result


def parse_intervals(body: object) -> list[dict]:
    """Erkannte Intervalle einer Aktivitaet, Zeiten in Sekunden ab Start."""
    rows = (body.get("icu_intervals") or []) if isinstance(body, dict) else None
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise IcuError("unerwartete Antwort von intervals.icu")
    result = []
    for row in rows:
        start, end = _number(row.get("start_time")), _number(row.get("end_time"))
        if start is None or end is None:
            continue
        watts, hr = _number(row.get("average_watts")), _number(row.get("average_heartrate"))
        result.append({
            "from": int(start), "to": int(end), "work": row.get("type") == "WORK",
            "watts": None if watts is None else round(watts), "hr": None if hr is None else round(hr),
        })
    return result


def parse_activity(data: dict) -> ActivityRecord | None:
    """Aktivitaet aus der API-Antwort; None ohne Datum und bei Strava-Importen.

    Strava-Fahrten liefert die API nur als Huelle ohne Werte (`_note` bzw. `source`).
    """
    start = data.get("start_date_local")
    if not data.get("id") or not isinstance(start, str):
        return None
    if data.get("_note") or data.get("source") == "STRAVA":
        logger.info("Strava-Aktivitaet %s uebersprungen (ueber die API ohne Werte)", data["id"])
        return None
    trainer = data.get("trainer")
    z2_mins = _number(data.get("icu_power_hr_z2_mins"))
    moving = _number(data.get("moving_time"))
    return ActivityRecord(
        icu_id=str(data["id"]),
        day=date.fromisoformat(start[:10]),
        type=str(data.get("type") or "Other"),
        name=data.get("name"),
        moving_seconds=int(moving) if moving is not None else None,
        joules=_number(data.get("icu_joules")),
        calories=_number(data.get("calories")),
        training_load=_number(data.get("icu_training_load")),
        avg_watts=_number(data.get("icu_average_watts")),
        weighted_watts=_number(data.get("icu_weighted_avg_watts")),
        avg_hr=_number(data.get("average_heartrate")),
        intensity=_number(data.get("icu_intensity")),
        trainer=trainer if isinstance(trainer, bool) else None,
        decoupling=_number(data.get("decoupling")),
        power_hr_z2=_number(data.get("icu_power_hr_z2")),
        power_hr_z2_mins=int(z2_mins) if z2_mins is not None else None,
        elevation_gain=_number(data.get("total_elevation_gain")),
        zone_secs=parse_power_zones(data.get("icu_zone_times")),
        hr_zone_secs=parse_hr_zones(data.get("icu_hr_zone_times")),
    )


def parse_wellness(data: dict) -> WellnessRecord | None:
    """Wellness-Tag aus der API-Antwort (`id` ist das Datum)."""
    day = data.get("id")
    if not isinstance(day, str):
        return None
    sleep = _number(data.get("sleepSecs"))
    return WellnessRecord(
        day=date.fromisoformat(day[:10]),
        resting_hr=_number(data.get("restingHR")),
        hrv=_number(data.get("hrv")),
        weight_kg=_number(data.get("weight")),
        body_fat_pct=_number(data.get("bodyFat")),
        sleep_secs=int(sleep) if sleep is not None else None,
        sleep_score=_number(data.get("sleepScore")),
        ctl=_number(data.get("ctl")),
        atl=_number(data.get("atl")),
    )


def parse_ride_ftp(settings: list[dict]) -> int | None:
    """FTP (W) der Rad-Sport-Settings (Ride/VirtualRide); `ftp`, sonst `indoor_ftp`. None, wenn nicht gesetzt."""
    for entry in settings:
        types = entry.get("types")
        if not isinstance(types, list) or not RIDE_TYPES & set(types):
            continue
        for key in ("ftp", "indoor_ftp"):
            watts = _number(entry.get(key))
            if watts is not None and watts > 0:
                return round(watts)
    return None


class IcuClient:
    """Minimaler Lese-Client fuer die intervals.icu-API."""

    def __init__(self, api_key: str, athlete_id: str = "0") -> None:
        self._auth = ("API_KEY", api_key)
        self._athlete = athlete_id

    def _request(self, method: str, path: str, **kwargs) -> requests.Response:
        try:
            response = requests.request(method, f"{BASE_URL}{path}", auth=self._auth, timeout=TIMEOUT_S, **kwargs)
        except requests.RequestException as exc:
            raise IcuError(f"intervals.icu nicht erreichbar: {exc.__class__.__name__}") from exc
        if response.status_code in (401, 403):
            raise IcuError("API-Key ungültig (intervals.icu → Settings → Developer Settings)")
        if response.status_code != 200:
            raise IcuError(f"intervals.icu antwortet mit HTTP {response.status_code}")
        return response

    def _get(self, path: str, params: dict) -> list:
        response = self._request("GET", path, params=params)
        try:
            body = response.json()
        except ValueError as exc:
            raise IcuError("keine gültige JSON-Antwort von intervals.icu") from exc
        if not isinstance(body, list):
            raise IcuError("unerwartete Antwort von intervals.icu")
        return body

    @staticmethod
    def _parsed(parser, row: dict):
        """Parst einen Eintrag; ein kaputtes Feld (Datum, Zahl) wird zu IcuError statt zu einem 500."""
        try:
            return parser(row)
        except (ValueError, OverflowError) as exc:
            raise IcuError("unerwartete Felder in der Antwort von intervals.icu") from exc

    def fetch_activities(self, oldest: date, newest: date) -> list[ActivityRecord]:
        """Aktivitaeten im Zeitraum (inklusive)."""
        rows = self._get(
            f"/athlete/{self._athlete}/activities",
            {"oldest": oldest.isoformat(), "newest": newest.isoformat(), "fields": ACTIVITY_FIELDS},
        )
        return [a for a in (self._parsed(parse_activity, r) for r in rows if isinstance(r, dict)) if a is not None]

    def fetch_wellness(self, oldest: date, newest: date) -> list[WellnessRecord]:
        """Wellness-Tage im Zeitraum (inklusive)."""
        rows = self._get(f"/athlete/{self._athlete}/wellness", {"oldest": oldest.isoformat(), "newest": newest.isoformat()})
        return [w for w in (self._parsed(parse_wellness, r) for r in rows if isinstance(r, dict)) if w is not None]

    def fetch_power_curves(self, curves: list[str]) -> dict[str, dict[int, float]]:
        """Leistungskurven je Zeitraum (`r.JJJJ-MM-TT.JJJJ-MM-TT`) aus allen Radfahrten."""
        response = self._request(
            "GET", f"/athlete/{self._athlete}/power-curves", params={"type": "Ride", "curves": ",".join(curves)}
        )
        try:
            body = response.json()
        except ValueError as exc:
            raise IcuError("keine gültige JSON-Antwort von intervals.icu") from exc
        return self._parsed(parse_power_curves, body)

    def fetch_streams(self, icu_id: str) -> dict[str, list]:
        """Sekundenwerte einer Aktivitaet."""
        response = self._request("GET", f"/activity/{icu_id}/streams.json", params={"types": ",".join(STREAM_TYPES)})
        try:
            body = response.json()
        except ValueError as exc:
            raise IcuError("keine gültige JSON-Antwort von intervals.icu") from exc
        return parse_streams(body)

    def fetch_zone_limits(self, icu_id: str) -> dict[str, list[int]]:
        """Zonengrenzen, mit denen intervals.icu diese Aktivitaet ausgewertet hat."""
        response = self._request("GET", f"/activity/{icu_id}")
        try:
            body = response.json()
        except ValueError as exc:
            raise IcuError("keine gültige JSON-Antwort von intervals.icu") from exc
        return parse_zone_limits(body)

    def fetch_intervals(self, icu_id: str) -> list[dict]:
        """Von intervals.icu erkannte Intervalle einer Aktivitaet."""
        response = self._request("GET", f"/activity/{icu_id}/intervals")
        try:
            body = response.json()
        except ValueError as exc:
            raise IcuError("keine gültige JSON-Antwort von intervals.icu") from exc
        return parse_intervals(body)

    def fetch_sport_settings(self) -> list[dict]:
        """Sport-Settings des Athleten (je Sportart FTP, Zonen, ...)."""
        rows = self._get(f"/athlete/{self._athlete}/sport-settings", {})
        return [r for r in rows if isinstance(r, dict)]

    def fetch_workout_events(self, oldest: date, newest: date) -> list[dict]:
        """Geplante Workouts (Kalender-Events) im Zeitraum (inklusive)."""
        rows = self._get(
            f"/athlete/{self._athlete}/events",
            {"oldest": oldest.isoformat(), "newest": newest.isoformat(), "category": "WORKOUT"},
        )
        return [r for r in rows if isinstance(r, dict)]

    def upsert_workouts(self, events: list[dict]) -> None:
        """Legt Workouts an bzw. aktualisiert sie anhand von external_id."""
        self._request("POST", f"/athlete/{self._athlete}/events/bulk", params={"upsert": "true"}, json=events)

    def delete_event(self, event_id: int | str) -> None:
        """Loescht ein Kalender-Event."""
        self._request("DELETE", f"/athlete/{self._athlete}/events/{event_id}")


def get_state(key: str) -> str | None:
    """Wert aus integration_state."""
    row = IntegrationState.query.filter_by(key=key).first()
    return row.value if row else None


def _set_state(key: str, value: str | None) -> None:
    row = IntegrationState.query.filter_by(key=key).first()
    if row is None:
        db.session.add(IntegrationState(key=key, value=value))
    else:
        row.value = value


def _sync_ftp(client: IcuClient, today: date, result: SyncResult) -> None:
    """Uebernimmt eine Aenderung des intervals.icu-FTP als FtpTest (Quelle `intervals`).

    Nur bei Aenderung gegenueber dem zuletzt gesehenen Wert; so gewinnt ein manueller Ramp-Test,
    bis sich der intervals.icu-Wert aendert. Beim ersten Sync wird nur angelegt, wenn es noch keinen Test gibt.
    Ein Fehler beim Lesen bricht den Sync nicht ab (Hinweis in `notes`).
    """
    try:
        ftp = parse_ride_ftp(client.fetch_sport_settings())
    except IcuError as exc:
        result.notes.append(f"FTP konnte nicht aus intervals.icu gelesen werden: {exc}")
        return
    if ftp is None:
        return
    seen = get_state(STATE_ICU_FTP)
    _set_state(STATE_ICU_FTP, str(ftp))
    if seen == str(ftp):
        return
    latest = FtpTest.query.order_by(FtpTest.test_date.desc(), FtpTest.created_at.desc()).first()
    if latest is not None and (seen is None or latest.ftp_watts == ftp):
        return
    db.session.add(FtpTest(test_date=today, best_1min_power_watts=0, ftp_watts=ftp, source="intervals"))
    result.ftp_updated = True
    result.ftp_watts = ftp


def _upsert_activities(records: list[ActivityRecord], oldest: date, newest: date, result: SyncResult) -> None:
    existing = {
        a.icu_id: a for a in IcuActivity.query.filter(IcuActivity.day >= oldest, IcuActivity.day <= newest).all()
    }
    seen = set()
    for record in records:
        seen.add(record.icu_id)
        row = existing.get(record.icu_id) or IcuActivity.query.filter_by(icu_id=record.icu_id).first()
        if row is None:
            row = IcuActivity(icu_id=record.icu_id)
            db.session.add(row)
        for name in ACTIVITY_COLUMNS:
            setattr(row, name, getattr(record, name))
        row.history = False  # liegt im Sync-Fenster (z. B. Datum korrigiert): zaehlt wie jede Sync-Fahrt
        result.activities += 1
    for icu_id, row in existing.items():
        if icu_id not in seen:
            _delete_activity(row)
            result.activities_removed += 1


def _delete_activity(row: IcuActivity) -> None:
    """Entfernt eine Aktivitaet samt Verlaufsdaten (GPS, Puls, Watt)."""
    IcuRideDetail.query.filter_by(icu_id=row.icu_id).delete()
    db.session.delete(row)


def _auto_checkin(row: IcuWellness, linked_ids: set[int], result: SyncResult, fresh: bool) -> None:
    """Legt aus dem Wiegewert einen Check-in an bzw. aktualisiert den verknuepften.

    `fresh`: der Wert hat sich seit dem letzten Sync geaendert; nur dann wird ein verknuepfter Check-in
    ueberschrieben, damit manuelle Korrekturen nicht bei jedem Sync verloren gehen.
    """
    if row.checkin_id is not None:
        checkin = db.session.get(Checkin, row.checkin_id)
        if checkin is not None:
            if not fresh:
                return
            changed = checkin.weight_kg != row.weight_kg or (
                row.body_fat_pct is not None and checkin.bodyfat_pct != row.body_fat_pct
            )
            checkin.weight_kg = row.weight_kg
            if row.body_fat_pct is not None:
                checkin.bodyfat_pct = row.body_fat_pct
            result.checkins_updated += int(changed)
            return
    same_day = Checkin.query.filter_by(checkin_date=row.day).all()
    if any(c.id not in linked_ids for c in same_day):
        return  # manueller Check-in hat Vorrang
    previous = (
        Checkin.query.filter(Checkin.checkin_date <= row.day)
        .order_by(Checkin.checkin_date.desc(), Checkin.created_at.desc())
        .first()
    ) or Checkin.query.order_by(Checkin.checkin_date.asc()).first()
    if previous is None:
        note = "Für Auto-Check-ins einmal manuell einchecken (Muskelmasse/Körperfett als Startwert)."
        if note not in result.notes:
            result.notes.append(note)
        return
    checkin = Checkin(
        checkin_date=row.day,
        weight_kg=row.weight_kg,
        bodyfat_pct=row.body_fat_pct if row.body_fat_pct is not None else previous.bodyfat_pct,
        muscle_kg=previous.muscle_kg,  # liefert intervals.icu nicht; fliesst in keine Berechnung ein
    )
    db.session.add(checkin)
    db.session.flush()
    row.checkin_id = checkin.id
    linked_ids.add(checkin.id)
    result.checkins_created += 1


def _upsert_wellness(records: list[WellnessRecord], result: SyncResult) -> None:
    linked_ids = {w.checkin_id for w in IcuWellness.query.filter(IcuWellness.checkin_id.isnot(None)).all()}
    for record in sorted(records, key=lambda r: r.day):
        row = IcuWellness.query.filter_by(day=record.day).first()
        if row is None:
            row = IcuWellness(day=record.day)
            db.session.add(row)
        fresh = (row.weight_kg, row.body_fat_pct) != (record.weight_kg, record.body_fat_pct)
        for name in ("resting_hr", "hrv", "weight_kg", "body_fat_pct", "sleep_secs", "sleep_score", "ctl", "atl"):
            setattr(row, name, getattr(record, name))
        result.wellness_days += 1
        if row.weight_kg:
            db.session.flush()
            _auto_checkin(row, linked_ids, result, fresh)


def sync(client: IcuClient, today: date, days: int = SYNC_WINDOW_DAYS) -> SyncResult:
    """Holt Aktivitaeten und Wellness der letzten `days` Tage und gleicht die DB ab.

    Args:
        client: intervals.icu-Client (in Tests ein Fake mit denselben Methoden).
        today: Bezugsdatum (Ende des Fensters).
        days: Fenstergroesse rueckwaerts.

    Returns:
        SyncResult mit Anzahlen und Hinweisen.

    Raises:
        IcuError: bei Fehlern der API; last_error wird gespeichert.
    """
    oldest = today - timedelta(days=days)
    result = SyncResult()
    try:
        activities = client.fetch_activities(oldest, today)
        wellness = client.fetch_wellness(oldest, today)
        _upsert_activities(activities, oldest, today, result)
        _upsert_wellness(wellness, result)
        _sync_ftp(client, today, result)
        _set_state(STATE_LAST_SYNC, datetime.now(timezone.utc).isoformat())
        _set_state(STATE_LAST_ERROR, None)
        db.session.commit()
    except (IcuError, SQLAlchemyError) as exc:
        db.session.rollback()
        error = exc if isinstance(exc, IcuError) else IcuError("Datenbankfehler beim Sync")
        _set_state(STATE_LAST_ERROR, str(error))
        db.session.commit()
        logger.warning("intervals.icu-Sync fehlgeschlagen: %s", exc)
        raise error from exc
    logger.info("intervals.icu-Sync: %s", result)
    return result


def _backfill_activities(records: list[ActivityRecord], oldest: date, newest: date, result: BackfillResult) -> None:
    """Neue Zeilen werden als `history` markiert; bestehende Sync-Zeilen nur um Dashboard-Felder ergaenzt."""
    seen = set()
    for record in records:
        seen.add(record.icu_id)
        row = IcuActivity.query.filter_by(icu_id=record.icu_id).first()
        if row is None:
            row = IcuActivity(icu_id=record.icu_id, history=True)
            db.session.add(row)
            result.activities_added += 1
        else:
            result.activities_updated += 1
        for name in ACTIVITY_COLUMNS if row.history else DASHBOARD_FIELDS:
            setattr(row, name, getattr(record, name))
    # entfernen nur eigene Zeilen: Sync-Zeilen bestimmen kcal vergangener Tage
    own = IcuActivity.query.filter(
        IcuActivity.history.is_(True), IcuActivity.day >= oldest, IcuActivity.day <= newest
    ).all()
    for row in own:
        if row.icu_id not in seen:
            _delete_activity(row)
            result.activities_removed += 1


def backfill(client: IcuClient, today: date) -> BackfillResult:
    """Holt einmalig die Historie vor dem Sync-Fenster fuer Auswertungen (wiederholbar).

    Schreibt nur Aktivitaeten sowie Fitness/Ermuedung: keine Check-ins, kein Gewicht, keine Ruhe-HF/HRV,
    kein FTP. Erst wird alles geholt, dann in einer Transaktion geschrieben.

    Args:
        client: intervals.icu-Client.
        today: Bezugsdatum.

    Returns:
        BackfillResult mit Anzahlen.

    Raises:
        IcuError: bei Fehlern der API oder der DB; dann ist nichts geschrieben.
    """
    oldest = today - timedelta(days=HISTORY_DAYS)
    newest = today - timedelta(days=SYNC_WINDOW_DAYS + 1)
    activities: list[ActivityRecord] = []
    wellness: list[WellnessRecord] = []
    start = oldest
    while start <= newest:
        end = min(start + timedelta(days=HISTORY_CHUNK_DAYS - 1), newest)
        activities += client.fetch_activities(start, end)
        wellness += client.fetch_wellness(start, end)
        start = end + timedelta(days=1)

    result = BackfillResult()
    try:
        _backfill_activities(activities, oldest, newest, result)
        for record in wellness:
            row = IcuWellness.query.filter_by(day=record.day).first()
            if row is None:
                row = IcuWellness(day=record.day)
                db.session.add(row)
            row.ctl, row.atl = record.ctl, record.atl
            result.wellness_days += 1
        _set_state(STATE_HISTORY_LOADED, datetime.now(timezone.utc).isoformat())
        db.session.commit()
    except SQLAlchemyError as exc:
        db.session.rollback()
        logger.warning("intervals.icu-Nachimport fehlgeschlagen: %s", exc)
        raise IcuError("Datenbankfehler beim Nachimport") from exc
    logger.info("intervals.icu-Nachimport: %s", result)
    return result


def is_stale(now: datetime, max_age: timedelta = STALE_AFTER) -> bool:
    """True, wenn noch nie oder vor mehr als `max_age` synchronisiert wurde."""
    last = get_state(STATE_LAST_SYNC)
    return last is None or now - datetime.fromisoformat(last) > max_age


def configured_client() -> "IcuClient | None":
    """Client aus der App-Konfiguration; INTERVALS_ICU_CLIENT ersetzt ihn in Tests durch einen Fake."""
    injected = current_app.config.get("INTERVALS_ICU_CLIENT")
    if injected is not None:
        return injected
    api_key = current_app.config.get("INTERVALS_ICU_API_KEY")
    return IcuClient(api_key) if api_key else None


def _external_id(day: date) -> str:
    return f"{EXTERNAL_ID_PREFIX}{day.isoformat()}"


def _workout_event(day: date, session: CyclingSession) -> dict:
    return {
        "category": "WORKOUT",
        "type": "Ride",
        "start_date_local": f"{day.isoformat()}T00:00:00",
        "name": session.title,
        "external_id": _external_id(day),
        "filename": f"{day.isoformat()}.zwo",
        "file_contents": session_to_zwo(session),
    }


def push_workouts(client: IcuClient, sessions: dict[date, CyclingSession | None]) -> PushResult:
    """Gleicht die geplanten Radeinheiten mit dem intervals.icu-Kalender ab (von dort weiter zu Zwift).

    Eigene Workouts (external_id) der Tage in `sessions` werden geloescht und fuer Tage mit Einheit neu
    angelegt: Zwift uebernimmt ein bestehendes, nur aktualisiertes Event nicht zuverlaessig (z.B. nach
    einem Tagetausch). Fremde Kalender-Eintraege und Tage ausserhalb von `sessions` bleiben unberuehrt.

    Args:
        client: intervals.icu-Client (in Tests ein Fake mit denselben Methoden).
        sessions: Tag -> Einheit, None = an diesem Tag kein Workout.

    Returns:
        PushResult mit Anzahlen.

    Raises:
        IcuError: bei Fehlern der API; last_push_error wird gespeichert.
    """
    result = PushResult()
    if not sessions:
        return result
    events = [_workout_event(day, s) for day, s in sorted(sessions.items()) if s is not None]
    own_ids = {_external_id(day) for day in sessions}
    try:
        for event in client.fetch_workout_events(min(sessions), max(sessions)):
            if event.get("external_id") in own_ids:
                client.delete_event(event["id"])
                result.deleted += 1
        if events:
            client.upsert_workouts(events)
    except IcuError as exc:
        _set_state(STATE_LAST_PUSH_ERROR, str(exc))
        db.session.commit()
        logger.warning("Workout-Push zu intervals.icu fehlgeschlagen: %s", exc)
        raise
    result.upserted = len(events)
    _set_state(STATE_LAST_PUSH_ERROR, None)
    db.session.commit()
    logger.info("Workout-Push zu intervals.icu: %s", result)
    return result
