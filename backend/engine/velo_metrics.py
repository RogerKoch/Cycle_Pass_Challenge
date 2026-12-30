"""Kennzahlen der Velo-Seite (reine Funktionen, ohne DB). Regeln: docs/specs/2026-12-26-velo-dashboard-plan.md."""

import re
from datetime import date

from backend.engine.imported_training import ActivityRecord
from backend.engine.week_plan import STATUS_DONE, STATUS_MODIFIED, STATUS_SKIPPED

REFERENCE_HR = 135  # bpm, Puls fuer "Leistung bei festem Puls"
MIN_POWER_HR_MINUTES = 20  # weniger Minuten in Puls-Z2 sind zu zufaellig
MIN_DECOUPLING_SECONDS = 90 * 60
MAX_DECOUPLING_INTENSITY = 76  # IF in %, darueber ist es keine Grundlagenfahrt
DECOUPLING_LIMIT_PCT = 5
FORM_WARNING_LIMIT = -30  # Grenze zu "Sehr muede" (Faustregel nach Friel), wie die Zonen im Chart

DAY_INDOOR = "indoor"
DAY_OUTDOOR = "outdoor"
DAY_DONE = "done"  # Rueckmeldung ohne importierte Fahrt
DAY_SKIPPED = "skipped"
DAY_PLANNED = "planned"


def is_indoor(ride: ActivityRecord) -> bool:
    """True fuer Fahrten auf der Rolle (virtuell oder als Trainer markiert)."""
    return ride.type == "VirtualRide" or bool(ride.trainer)


def form_warning(form: float) -> bool:
    """True, wenn die Form tiefer liegt als -30."""
    return form < FORM_WARNING_LIMIT


def power_at_reference_hr(ride: ActivityRecord) -> float | None:
    """Watt beim Referenzpuls aus Watt je Schlag in Puls-Z2; None ohne genug Zeit in Z2."""
    if not ride.power_hr_z2 or (ride.power_hr_z2_mins or 0) < MIN_POWER_HR_MINUTES:
        return None
    return ride.power_hr_z2 * REFERENCE_HR


def long_ride_decoupling(ride: ActivityRecord) -> float | None:
    """Puls-Drift in % (intervals.icu: decoupling), nur fuer lange, lockere Fahrten; sonst None."""
    if ride.decoupling is None or (ride.moving_seconds or 0) < MIN_DECOUPLING_SECONDS:
        return None
    if ride.intensity is not None and ride.intensity >= MAX_DECOUPLING_INTENSITY:
        return None
    return ride.decoupling


def day_state(day: date, today: date, rides: list[ActivityRecord], status: str | None, ride_planned: bool) -> str | None:
    """Zustand eines Kalendertags.

    Args:
        day: der Tag.
        today: heute.
        rides: importierte Fahrten des Tages.
        status: Rueckmeldung des Kalendertags; None vor Programmstart.
        ride_planned: True, wenn der Plan an dem Tag eine Radeinheit hat.

    Returns:
        Zustand oder None fuer einen Tag ohne Velo.
    """
    if rides:
        return DAY_INDOOR if all(is_indoor(r) for r in rides) else DAY_OUTDOOR
    if not ride_planned or status is None:
        return None
    if status in (STATUS_DONE, STATUS_MODIFIED):
        return DAY_DONE
    if status == STATUS_SKIPPED or day < today:
        return DAY_SKIPPED
    return DAY_PLANNED


def display_name(name: str | None) -> str | None:
    """Fahrtname ohne den Zusatz, den Zwift bei Workouts aus intervals.icu voranstellt."""
    return re.sub(r"intervals[ .]icu:\s*", "", name, flags=re.IGNORECASE) if name else name


def outdoor_elevation(rides: list[ActivityRecord]) -> float:
    """Hoehenmeter der Fahrten draussen (auf der Rolle sind sie virtuell)."""
    return sum(r.elevation_gain or 0 for r in rides if not is_indoor(r))


def zone_hours(seconds: list[list[int] | None]) -> list[float]:
    """Stunden je Zone aus den Zonenzeiten mehrerer Fahrten."""
    totals = [0.0] * 7
    for values in seconds:
        for index, value in enumerate(values or []):
            totals[index] += value / 3600
    return totals


def ride_load(rides: list[ActivityRecord]) -> float | None:
    """Summe der Trainingsbelastung; None, wenn keine Fahrt eine hat."""
    loads = [r.training_load for r in rides if r.training_load is not None]
    return sum(loads) if loads else None
