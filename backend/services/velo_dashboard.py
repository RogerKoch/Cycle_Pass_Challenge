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
from backend.services.training_calendar import peek_week, resolve_cycling

RANGE_PROGRAM = "program"
RANGE_YEAR = "12m"
RANGES = (RANGE_PROGRAM, RANGE_YEAR)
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
            "form_warning": metrics.form_warning(latest.ctl, form),
            "fitness_delta": latest.ctl - earlier.ctl if earlier else None,
        },
        "reason": None,
    }


def _weeks(profile: UserProfile, start: date, today: date, rides: dict[date, list[ActivityRecord]]) -> list[dict]:
    """Stunden je Woche: Ist aus Fahrten, sonst aus der Rueckmeldung; Soll aus dem Plan ab Programmstart."""
    first, last = week_start(start), week_start(today) + timedelta(days=6)
    plan = _plan(profile, first, last)
    weeks = []
    monday = first
    while monday <= today:
        actual = 0.0
        planned = []
        for day in (monday + timedelta(days=i) for i in range(7)):
            row, session = plan.get(day, (None, None))
            if session is not None:
                planned.append(session.minutes)
            if day in rides:
                actual += sum(r.moving_seconds or 0 for r in rides[day]) / 60
            elif row is not None and row.status in (STATUS_DONE, STATUS_MODIFIED):
                if row.actual_minutes is not None:
                    actual += row.actual_minutes
                elif session is not None:
                    actual += session.minutes
        in_program = monday + timedelta(days=6) >= profile.program_start_date
        weeks.append({
            "date": monday.isoformat(),
            "hours": actual / 60,
            "target_hours": sum(planned) / 60 if in_program else None,
        })
        monday += timedelta(days=7)
    return weeks


def _series(rides: dict[date, list[ActivityRecord]], start: date, value) -> list[dict]:
    """Ein Punkt je Tag ab `start`: Mittel der Fahrten, fuer die `value` etwas liefert."""
    points = []
    for day, records in sorted(rides.items()):
        values = [v for v in (value(r) for r in records) if v is not None]
        if day >= start and values:
            points.append({"date": day.isoformat(), "value": sum(values) / len(values)})
    return points


def _ftp_per_kg(start: date, today: date) -> list[dict]:
    """FTP je kg, mit dem letzten Gewicht bis zum Testtag."""
    checkins = Checkin.query.order_by(Checkin.checkin_date, Checkin.created_at).all()
    points = []
    tests = FtpTest.query.filter(FtpTest.test_date >= start, FtpTest.test_date <= today)
    for test in tests.order_by(FtpTest.test_date, FtpTest.created_at).all():
        weight = next((c.weight_kg for c in reversed(checkins) if c.checkin_date <= test.test_date), None)
        if weight:
            points.append({"date": test.test_date.isoformat(), "value": test.ftp_watts / weight})
    return points


def overview(profile: UserProfile, today: date, selected: str) -> dict:
    """Uebersicht: Kacheln und Verlaeufe ab Programmstart oder ueber 12 Monate.

    Args:
        profile: Nutzerprofil.
        today: heute.
        selected: RANGE_PROGRAM oder RANGE_YEAR.

    Returns:
        JSON-faehiges dict; jedes Element traegt Daten oder `reason`.
    """
    start = today - timedelta(days=YEAR_DAYS) if selected == RANGE_YEAR else profile.program_start_date
    rides = _rides(start - timedelta(days=start.weekday()), today)
    wellness = IcuWellness.query.filter(
        IcuWellness.day >= start, IcuWellness.day <= today, IcuWellness.ctl.isnot(None), IcuWellness.atl.isnot(None)
    ).order_by(IcuWellness.day).all()
    started = start <= today
    empty = None if started else f"Das Programm startet am {start:%d.%m.%Y}. Frühere Werte: 12 Monate wählen."
    return {
        "range": selected,
        "start": start.isoformat(),
        "tiles": _tiles(today),
        "weeks": _element("points", _weeks(profile, start, today, rides) if started else [], empty),
        "fitness": _element(
            "points",
            [{"date": w.day.isoformat(), "fitness": w.ctl, "form": w.ctl - w.atl} for w in wellness],
            empty or "Noch keine Fitness-Werte von intervals.icu.",
        ),
        "power": {
            **_element(
                "points", _series(rides, start, metrics.power_at_reference_hr),
                empty or "Braucht Fahrten mit Leistungsmesser und mindestens 20 Minuten in Puls-Zone 2.",
            ),
            "reference_hr": metrics.REFERENCE_HR,
        },
        "decoupling": {
            **_element(
                "points", _series(rides, start, metrics.long_ride_decoupling),
                empty or "Braucht lockere Fahrten ab 90 Minuten mit Puls und Leistung.",
            ),
            "limit_pct": metrics.DECOUPLING_LIMIT_PCT,
        },
        "ftp": _element(
            "points", _ftp_per_kg(start, today), empty or "Braucht einen FTP-Test und ein Gewicht davor."
        ),
    }


def _ride_details(ride: ActivityRecord) -> dict:
    """Kennzahlen einer Fahrt fuer die Tagesdetails."""
    return {
        "name": ride.name,
        "indoor": metrics.is_indoor(ride),
        "minutes": ride.moving_seconds / 60 if ride.moving_seconds else None,
        "load": ride.training_load,
        "avg_watts": ride.avg_watts,
        "weighted_watts": ride.weighted_watts,
        "avg_hr": ride.avg_hr,
        "intensity": ride.intensity,
        "decoupling": ride.decoupling,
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
