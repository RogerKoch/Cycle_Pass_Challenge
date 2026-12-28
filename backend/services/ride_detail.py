"""Seite einer einzelnen Fahrt: Kennzahlen, geplante Einheit und Verlaufsdaten."""

from datetime import datetime, timezone

from backend.engine import velo_metrics as metrics
from backend.engine.cycling_sessions import session_watts
from backend.engine.ride_streams import condense
from backend.extensions import db
from backend.integrations.intervals_icu import IcuClient, IcuError
from backend.models.ftp_tests import FtpTest
from backend.models.intervals import IcuActivity, IcuRideDetail
from backend.models.user_profile import UserProfile
from backend.services.velo_dashboard import _plan

GPS_KEYS = ("lat", "lng", "altitude")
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


def _load_streams(client: IcuClient | None, icu_id: str, indoor: bool, reload: bool) -> tuple[dict, str | None]:
    """Verlaufsdaten aus der DB, sonst von intervals.icu; (Daten, Grund falls leer)."""
    cached = db.session.get(IcuRideDetail, icu_id)
    if cached is not None and not reload:
        return cached.data, None if cached.data else NO_STREAMS
    if client is None:
        return (cached.data if cached else {}), "Braucht die Verbindung zu intervals.icu."
    try:
        streams = condense(client.fetch_streams(icu_id))
    except IcuError as exc:
        return (cached.data if cached else {}), str(exc)
    if indoor:  # auf der Rolle ist die Strecke virtuell
        streams = {k: v for k, v in streams.items() if k not in GPS_KEYS}
    if not streams.get("time"):
        if cached is not None and cached.data:  # beim Neuladen nichts verlieren
            return cached.data, NO_STREAMS
        streams = {}  # auch "nichts" merken, sonst fragt jedes Oeffnen erneut
    if cached is None:
        cached = IcuRideDetail(icu_id=icu_id)
        db.session.add(cached)
    cached.data = streams
    cached.fetched_at = datetime.now(timezone.utc)
    db.session.commit()
    return streams, None if streams else NO_STREAMS


def ride_detail(profile: UserProfile, icu_id: str, client: IcuClient | None, reload: bool = False) -> dict | None:
    """Alles fuer die Fahrt-Seite.

    Args:
        profile: Nutzerprofil (fuer die geplante Einheit).
        icu_id: intervals.icu-Kennung der Fahrt.
        client: intervals.icu-Client, None ohne API-Key.
        reload: Verlaufsdaten neu holen statt die gespeicherten zu nehmen.

    Returns:
        {"ride", "plan", "streams", "reason"}; None, wenn es die Fahrt nicht gibt oder sie ausgeblendet ist.
    """
    row = IcuActivity.query.filter_by(icu_id=icu_id, ignored=False).first()
    if row is None or not row.to_record().is_ride:
        return None
    indoor = metrics.is_indoor(row.to_record())
    streams, reason = _load_streams(client, icu_id, indoor, reload)
    ride = {
        "id": row.icu_id, "name": row.name, "date": row.day.isoformat(), "indoor": indoor,
        "minutes": row.moving_seconds / 60 if row.moving_seconds else None,
        "load": row.training_load, "avg_watts": row.avg_watts, "weighted_watts": row.weighted_watts,
        "avg_hr": row.avg_hr, "elevation_gain": None if indoor else row.elevation_gain,
        "zone_secs": row.zone_secs, "hr_zone_secs": row.hr_zone_secs,
    }
    return {"ride": ride, "plan": _planned(profile, row), "streams": streams, "reason": reason}
