"""Seite einer einzelnen Fahrt: Kennzahlen, geplante Einheit und Verlaufsdaten."""

from datetime import datetime, timezone

from backend.engine import ride_analysis
from backend.engine import velo_metrics as metrics
from backend.engine.cycling_sessions import session_watts
from backend.engine.ride_streams import condense
from backend.extensions import db
from backend.integrations.intervals_icu import IcuClient, IcuError
from backend.models.ftp_tests import FtpTest
from backend.models.intervals import IcuActivity, IcuRideDetail
from backend.models.user_profile import UserProfile
from backend.services.ride_fueling import ride_fueling
from backend.services.velo_dashboard import _plan, _rides

GPS_KEYS = ("lat", "lng", "altitude")
EXTRA_KEYS = ("zones", "intervals")  # neben den Verlaeufen gespeichert
NO_STREAMS = "Keine Verlaufsdaten: intervals.icu liefert für diese Fahrt nichts (z. B. Import über Strava)."


def _planned(profile: UserProfile, row: IcuActivity) -> dict | None:
    """Geplante Einheit des Tages mit Watt-Abschnitten (FTP, die an dem Tag galt)."""
    _, session = _plan(profile, row.day, row.day).get(row.day, (None, None))
    if session is None:
        return None
    test = FtpTest.query.filter(FtpTest.test_date <= row.day).order_by(FtpTest.test_date.desc()).first()
    segments, start = [], 0.0
    for segment in session_watts(session, test.ftp_watts if test else None).segments:
        end = start + segment.minutes * 60
        if segment.watts_low is not None:
            high = segment.watts_high if segment.watts_high is not None else segment.watts_low
            segments.append({"from": start, "to": end, "low": segment.watts_low, "high": high})
        start = end
    return {"title": session.title, "minutes": session.minutes, "segments": segments}


def _extras(client: IcuClient, icu_id: str, have: dict) -> dict:
    """Fehlende Zusatzdaten; was nicht klappt, fehlt und wird beim naechsten Oeffnen neu versucht."""
    result = {}
    for key, fetch in (("zones", client.fetch_zone_limits), ("intervals", client.fetch_intervals)):
        if key not in have:
            try:
                result[key] = fetch(icu_id)
            except IcuError:
                pass
    return result


def _store(cached: IcuRideDetail | None, icu_id: str, data: dict) -> None:
    if cached is None:
        cached = IcuRideDetail(icu_id=icu_id)
        db.session.add(cached)
    cached.data = data  # neues Objekt, sonst merkt SQLAlchemy die Aenderung nicht
    cached.fetched_at = datetime.now(timezone.utc)
    db.session.commit()


def _load(client: IcuClient | None, icu_id: str, indoor: bool, reload: bool) -> tuple[dict, str | None]:
    """Verlaufsdaten samt Zonen und Intervallen aus der DB, sonst von intervals.icu; (Daten, Grund falls keine Verlaeufe)."""
    cached = db.session.get(IcuRideDetail, icu_id)
    old = dict(cached.data) if cached else {}
    has_streams = bool(old.get("time"))
    if cached is not None and not reload:
        extras = _extras(client, icu_id, old) if client is not None else {}
        if extras:
            old.update(extras)
            _store(cached, icu_id, dict(old))
        return old, None if has_streams else NO_STREAMS
    if client is None:
        return old, "Braucht die Verbindung zu intervals.icu."
    try:
        streams = condense(client.fetch_streams(icu_id))
    except IcuError as exc:
        return old, str(exc)
    if indoor:  # auf der Rolle ist die Strecke virtuell
        streams = {k: v for k, v in streams.items() if k not in GPS_KEYS}
    if not streams.get("time"):
        if has_streams:  # beim Neuladen nichts verlieren
            return old, NO_STREAMS
        streams = {}  # auch "nichts" merken, sonst fragt jedes Oeffnen erneut
    kept = {key: old[key] for key in EXTRA_KEYS if key in old}  # beim Neuladen nichts verlieren
    data = {**streams, **kept, **_extras(client, icu_id, {})}
    _store(cached, icu_id, data)
    return data, None if streams else NO_STREAMS


def ride_detail(profile: UserProfile, icu_id: str, client: IcuClient | None, reload: bool = False) -> dict | None:
    """Alles fuer die Fahrt-Seite.

    Args:
        profile: Nutzerprofil (fuer die geplante Einheit).
        icu_id: intervals.icu-Kennung der Fahrt.
        client: intervals.icu-Client, None ohne API-Key.
        reload: Verlaufsdaten neu holen statt die gespeicherten zu nehmen.

    Returns:
        {"ride", "plan", "streams", "zone_limits", "reason", "blocks", "halves", "fueling"}; None, wenn es die Fahrt nicht gibt oder sie ausgeblendet ist.
    """
    row = IcuActivity.query.filter_by(icu_id=icu_id, ignored=False).first()
    if row is None or not row.to_record().is_ride:
        return None
    record = row.to_record()
    indoor = metrics.is_indoor(record)
    drift = metrics.long_ride_decoupling(record)
    data, reason = _load(client, icu_id, indoor, reload)
    streams = {k: v for k, v in data.items() if k not in EXTRA_KEYS}
    plan = _planned(profile, row)
    blocks = ride_analysis.blocks(data.get("intervals", []), plan["segments"] if plan else [])
    ride = {
        "id": row.icu_id, "name": metrics.display_name(row.name), "date": row.day.isoformat(), "indoor": indoor,
        "minutes": row.moving_seconds / 60 if row.moving_seconds else None,
        "load": row.training_load, "avg_watts": row.avg_watts, "weighted_watts": row.weighted_watts,
        "avg_hr": row.avg_hr, "elevation_gain": None if indoor else row.elevation_gain,
        "zone_secs": row.zone_secs, "hr_zone_secs": row.hr_zone_secs, "decoupling": drift,
    }
    return {
        "ride": ride, "plan": plan, "streams": streams,
        "zone_limits": data.get("zones", {}), "reason": reason,
        "blocks": blocks,
        "halves": None if drift is None else ride_analysis.half_comparison(streams),  # erklaert die Puls-Drift
        "fueling": ride_fueling(row.day, len(_rides(row.day, row.day).get(row.day, []))),
    }
