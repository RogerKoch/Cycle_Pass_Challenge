"""Daten der Velo-Seite: Kacheln, Wochenstunden, Verlaeufe und Monatskalender. Liest nur, schreibt nichts."""

from calendar import monthrange
from datetime import date, timedelta

from backend.engine import velo_metrics as metrics
from backend.engine.cycling_sessions import CyclingSession
from backend.engine.imported_training import ActivityRecord
from backend.engine.week_plan import STATUS_DONE, STATUS_MODIFIED, phase_week, week_start
from backend.models.checkins import Checkin
from backend.models.events import event_spans
from backend.models.ftp_tests import FtpTest
from backend.models.intervals import IcuActivity, IcuWellness
from backend.models.plan_adjustments import adjustment_spans
from backend.models.training_days import TrainingDay
from backend.models.user_profile import UserProfile
from backend.integrations.intervals_icu import CURVE_SECONDS, IcuClient, IcuError
from backend.services.ride_fueling import fueling_series
from backend.services.training_calendar import peek_week, resolve_cycling

YEAR_DAYS = 365
FITNESS_DELTA_DAYS = 28


def _rides(day_from: date, day_to: date) -> dict[date, list[ActivityRecord]]:
    """Fahrten je Tag, inklusive Nachimport (im Unterschied zu `imported_records`), ohne ausgeblendete."""
    rows = IcuActivity.query.filter(
        IcuActivity.day >= day_from, IcuActivity.day <= day_to, IcuActivity.ignored.is_(False)
    ).order_by(IcuActivity.day).all()
    result: dict[date, list[ActivityRecord]] = {}
    for row in rows:
        record = row.to_record()
        if record.is_ride:
            result.setdefault(record.day, []).append(record)
    return result


def _plan(profile: UserProfile, day_from: date, day_to: date) -> dict[date, tuple[TrainingDay, CyclingSession | None]]:
    """Kalendertag und geplante Radeinheit je Tag ab Programmstart, ohne Wochen anzulegen."""
    spans, events = adjustment_spans(), event_spans()
    result = {}
    monday = week_start(max(day_from, profile.program_start_date))
    while monday <= day_to:
        for row in peek_week(profile, monday):
            if not max(day_from, profile.program_start_date) <= row.day_date <= day_to:
                continue
            phase, week = phase_week(profile.program_start_date, row.day_date)
            session = resolve_cycling(row, phase.phase_id, week, spans, events, profile.indoor_months)
            result[row.day_date] = (row, session)
        monday += timedelta(days=7)
    return result


def _element(key: str, items: list, reason: str) -> dict:
    """Element der Antwort: Daten, sonst der Grund, warum es leer ist."""
    return {key: items, "reason": None if items else reason}


def _tiles(today: date) -> dict:
    rows = IcuWellness.query.filter(IcuWellness.day <= today, IcuWellness.ctl.isnot(None), IcuWellness.atl.isnot(None))
    latest = rows.order_by(IcuWellness.day.desc()).first()
    if latest is None:
        return {"values": None, "reason": "Noch keine Fitness-Werte von intervals.icu."}
    earlier = rows.filter(IcuWellness.day <= latest.day - timedelta(days=FITNESS_DELTA_DAYS)).order_by(
        IcuWellness.day.desc()
    ).first()
    form = latest.ctl - latest.atl
    return {
        "values": {
            "date": latest.day.isoformat(),
            "fitness": latest.ctl,
            "fatigue": latest.atl,
            "form": form,
            "form_warning": metrics.form_warning(form),
            "fitness_delta": latest.ctl - earlier.ctl if earlier else None,
        },
        "reason": None,
    }


def _hours_by_day(
    rides: dict[date, list[ActivityRecord]], plan: dict[date, tuple[TrainingDay, CyclingSession | None]]
) -> dict[date, float]:
    """Gefahrene Stunden je Tag: aus Fahrten, sonst aus der Rueckmeldung."""
    hours = {day: sum(r.moving_seconds or 0 for r in records) / 3600 for day, records in rides.items()}
    for day, (row, session) in plan.items():
        if day in rides or row.status not in (STATUS_DONE, STATUS_MODIFIED):
            continue
        if row.actual_minutes is not None:
            hours[day] = row.actual_minutes / 60
        elif session is not None:
            hours[day] = session.minutes / 60
    return hours


def _mondays(start: date, today: date) -> list[date]:
    """Montage aller Wochen von `start` bis heute."""
    first = week_start(start)
    return [first + timedelta(days=i) for i in range(0, (today - first).days + 1, 7)]


def _week_days(monday: date) -> list[date]:
    """Die sieben Tage einer Woche."""
    return [monday + timedelta(days=i) for i in range(7)]


def _weeks(
    profile: UserProfile, start: date, today: date, hours: dict[date, float],
    plan: dict[date, tuple[TrainingDay, CyclingSession | None]],
) -> list[dict]:
    """Stunden je Woche: Ist und Soll aus dem Plan ab Programmstart."""
    weeks = []
    for monday in _mondays(start, today):
        days = _week_days(monday)
        sessions = [plan[day][1] for day in days if day in plan]
        in_program = days[-1] >= profile.program_start_date
        weeks.append({
            "date": monday.isoformat(),
            "hours": sum(hours.get(day, 0) for day in days),
            "target_hours": sum(s.minutes for s in sessions if s is not None) / 60 if in_program else None,
        })
    return weeks


def _biggest_days(
    rides: dict[date, list[ActivityRecord]], hours: dict[date, float], start: date, today: date
) -> list[dict]:
    """Laengster Tag und groesstes Paar aufeinanderfolgender Fahrtage je Woche; leer ganz ohne Fahrten."""
    weeks = []
    for monday in _mondays(start, today):
        ridden = [day for day in _week_days(monday) if hours.get(day)]
        longest = pair = None
        if ridden:
            day = max(ridden, key=lambda d: hours[d])
            indoor = [metrics.is_indoor(r) for r in rides.get(day, [])]
            longest = {
                "date": day.isoformat(),
                "hours": hours[day],
                "indoor": any(indoor),
                "outdoor": not all(indoor),
                "elevation": metrics.outdoor_elevation(rides.get(day, [])) or None,
            }
        found = metrics.longest_pair(hours, monday)
        if found:
            second, total = found
            pair = {"from": (second - timedelta(days=1)).isoformat(), "to": second.isoformat(), "hours": total}
        weeks.append({"date": monday.isoformat(), "day": longest, "pair": pair})
    return weeks if any(w["day"] for w in weeks) else []


def _zone_weeks(rides: dict[date, list[ActivityRecord]], start: date, today: date) -> list[dict]:
    """Zonenstunden je Woche; leere Liste, wenn es im ganzen Zeitraum keine Werte gibt."""
    zones = []
    for monday in _mondays(start, today):
        week = [r for day in _week_days(monday) for r in rides.get(day, [])]
        zones.append({
            "date": monday.isoformat(),
            "power": metrics.zone_hours([r.zone_secs for r in week]),
            "hr": metrics.zone_hours([r.hr_zone_secs for r in week]),
        })
    return zones if any(any(w["power"]) or any(w["hr"]) for w in zones) else []


def _weight_until(day: date) -> float | None:
    """Gewicht des letzten Check-ins bis und mit `day`."""
    checkin = Checkin.query.filter(Checkin.checkin_date <= day).order_by(
        Checkin.checkin_date.desc(), Checkin.created_at.desc()
    ).first()
    return checkin.weight_kg if checkin else None


def power_curve(client: IcuClient | None, first: date, last: date) -> dict:
    """Beste Watt je Dauer im Zeitraum und im gleich langen davor (live von intervals.icu).

    Args:
        client: intervals.icu-Client, None ohne API-Key.
        first: erster Tag des Zeitraums.
        last: letzter Tag des Zeitraums.

    Returns:
        {"points": [{secs, now, before}], "reason": Grund, wenn leer}; mit Verbindung zusaetzlich
        "weight": {now, before} = letztes Gewicht bis zum Ende des jeweiligen Zeitraums, fuer W/kg.
    """
    if client is None:
        return _element("points", [], "Braucht die Verbindung zu intervals.icu.")
    before_last = first - timedelta(days=1)
    before_first = before_last - (last - first)
    now_id = f"r.{first.isoformat()}.{last.isoformat()}"
    before_id = f"r.{before_first.isoformat()}.{before_last.isoformat()}"
    try:
        curves = client.fetch_power_curves([now_id, before_id])
    except IcuError as exc:
        return _element("points", [], str(exc))
    now, before = curves.get(now_id, {}), curves.get(before_id, {})
    points = [{"secs": s, "now": now.get(s), "before": before.get(s)} for s in CURVE_SECONDS if now.get(s)]
    return {
        **_element("points", points, "Keine Leistungsdaten im Zeitraum."),
        "weight": {"now": _weight_until(last), "before": _weight_until(before_last)},
    }


def _series(rides: dict[date, list[ActivityRecord]], start: date, value) -> list[dict]:
    """Ein Punkt je Tag ab `start`: Mittel der Fahrten mit Wert, getrennt nach drinnen und draussen."""
    points = []
    for day, records in sorted(rides.items()):
        groups: dict[str, list[float]] = {"indoor": [], "outdoor": []}
        for ride in records:
            result = value(ride)
            if result is not None:
                groups["indoor" if metrics.is_indoor(ride) else "outdoor"].append(result)
        if day >= start and any(groups.values()):
            points.append({
                "date": day.isoformat(),
                **{place: sum(values) / len(values) if values else None for place, values in groups.items()},
            })
    return points


def _wkg(start: date, today: date) -> list[dict]:
    """W/kg je Tag; bei mehreren Eintraegen am selben Tag zaehlt der zuletzt erfasste."""
    tests = FtpTest.query.filter(FtpTest.test_date <= today).order_by(FtpTest.test_date, FtpTest.created_at)
    checkins = Checkin.query.filter(Checkin.checkin_date <= today).order_by(Checkin.checkin_date, Checkin.created_at)
    series = metrics.wkg_series(
        {t.test_date: t.ftp_watts for t in tests}, {c.checkin_date: c.weight_kg for c in checkins}, start, today
    )
    return [{**p, "date": p["date"].isoformat(), "ftp_date": p["ftp_date"].isoformat()} for p in series]


def overview(profile: UserProfile, today: date) -> dict:
    """Uebersicht: Kacheln und Verlaeufe ueber 12 Monate; den Ausschnitt waehlt das Frontend.

    Args:
        profile: Nutzerprofil.
        today: heute.

    Returns:
        JSON-faehiges dict; jedes Element traegt Daten oder `reason`.
    """
    start = today - timedelta(days=YEAR_DAYS)
    # ein Tag vor der ersten Woche: ein Tagespaar So + Mo zaehlt zur Woche des Montags
    first = week_start(start) - timedelta(days=1)
    rides = _rides(first, today)
    plan = _plan(profile, first, week_start(today) + timedelta(days=6))
    hours = _hours_by_day(rides, plan)
    wellness = IcuWellness.query.filter(
        IcuWellness.day >= start, IcuWellness.day <= today, IcuWellness.ctl.isnot(None), IcuWellness.atl.isnot(None)
    ).order_by(IcuWellness.day).all()
    weeks = _weeks(profile, start, today, hours, plan)
    if not any(w["hours"] or w["target_hours"] for w in weeks):
        weeks = []  # nur leere Wochen: Grund statt leerem Raster
    return {
        "program_start": profile.program_start_date.isoformat(),
        "start": start.isoformat(),
        "tiles": _tiles(today),
        "weeks": _element("points", weeks, "Noch keine Fahrten."),
        "fitness": _element(
            "points",
            [
                {"date": w.day.isoformat(), "fitness": w.ctl, "fatigue": w.atl, "form": w.ctl - w.atl}
                for w in wellness
            ],
            "Noch keine Fitness-Werte von intervals.icu.",
        ),
        "biggest_day": _element("points", _biggest_days(rides, hours, start, today), "Noch keine Fahrten."),
        "zones": _element(
            "points", _zone_weeks(rides, start, today),
            "Noch keine Zonenzeiten. «Historie erneut laden» holt sie nach.",
        ),
        "power": {
            **_element(
                "points", _series(rides, start, metrics.power_at_reference_hr),
                "Braucht Fahrten mit Leistungsmesser und mindestens 20 Minuten in Puls-Zone 2.",
            ),
            "reference_hr": metrics.REFERENCE_HR,
        },
        "decoupling": {
            **_element(
                "points", _series(rides, start, metrics.long_ride_decoupling),
                "Braucht lockere Fahrten ab 90 Minuten mit Puls und Leistung.",
            ),
            "limit_pct": metrics.DECOUPLING_LIMIT_PCT,
        },
        "wkg": _element(
            "points", _wkg(start, today), "Braucht eine FTP und ein Gewicht aus einem Check-in."
        ),
        "fueling": _element(
            "points",
            fueling_series({day: len(rides.get(day, [])) for day, h in hours.items() if h and day <= today}, start),
            "Braucht Einträge «Während dem Training» im Essprotokoll.",
        ),
    }


def _ride_details(ride: ActivityRecord) -> dict:
    """Kennzahlen einer Fahrt fuer die Tagesdetails."""
    return {
        "id": ride.icu_id,
        "name": metrics.display_name(ride.name),
        "indoor": metrics.is_indoor(ride),
        "minutes": ride.moving_seconds / 60 if ride.moving_seconds else None,
        "load": ride.training_load,
        "avg_watts": ride.avg_watts,
        "weighted_watts": ride.weighted_watts,
        "avg_hr": ride.avg_hr,
        "intensity": ride.intensity,
        "decoupling": metrics.long_ride_decoupling(ride),
    }


def month(profile: UserProfile, year: int, number: int, today: date) -> list[dict]:
    """Kalendertage eines Monats mit Zustand (engine.velo_metrics), Load, Fahrten und geplanter Einheit."""
    first = date(year, number, 1)
    last = date(year, number, monthrange(year, number)[1])
    rides = _rides(first, last)
    plan = _plan(profile, first, last)
    days = []
    for offset in range(last.day):
        day = first + timedelta(days=offset)
        row, session = plan.get(day, (None, None))
        records = rides.get(day, [])
        state = metrics.day_state(day, today, records, row.status if row else None, session is not None)
        days.append({
            "date": day.isoformat(),
            "state": state,
            "load": metrics.ride_load(records),
            "rides": [_ride_details(r) for r in records],
            "plan": {"title": session.title, "minutes": session.minutes} if session else None,
        })
    return days
