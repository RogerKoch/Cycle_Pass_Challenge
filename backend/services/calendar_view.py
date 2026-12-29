"""Kalendertag als JSON, genutzt vom Trainingskalender und vom Tagesplan."""

from dataclasses import asdict
from datetime import date

from backend.engine.cycling_sessions import (
    ALL_SLOTS,
    ENDURANCE_SLOTS,
    CyclingSession,
    is_deload_week,
    session_watts,
)
from backend.engine.event_prep import EventContext, event_context, strength_blocked
from backend.engine.imported_training import ActivityRecord
from backend.engine.plan_adjustments import (
    KIND_CORE_DAILY,
    KIND_STRENGTH_REDUCED,
    AdjustmentSpan,
    active_kinds,
    is_forced_deload,
)
from backend.engine.strength_sessions import mobility_routine
from backend.engine.week_plan import (
    STATUS_SKIPPED,
    DayPlan,
    phase_week,
    resolve_strength,
    suggest_reschedule,
    validate_week,
)
from backend.models.training_days import TrainingDay
from backend.models.user_profile import UserProfile
from backend.services.training_calendar import CalendarData, resolve_cycling


def day_plan(row: TrainingDay) -> DayPlan:
    """Gespeicherter Tag als DayPlan fuer die Wochenregeln."""
    return DayPlan(row.day_date, row.cycling_slot, row.strength_session, row.status)


def _serialize_cycling(session: CyclingSession, ftp_watts: int | None) -> dict:
    watts = session_watts(session, ftp_watts)
    return {
        "slot": session.slot,
        "title": session.title,
        "minutes": session.minutes,
        "intensity": session.intensity.value,
        "is_key": session.is_key,
        "adjustable": session.slot in ENDURANCE_SLOTS,
        "adjusted": session.adjusted,
        "indoor": session.indoor,
        "outdoor_minutes": session.outdoor_minutes,
        "zwift_hint": session.zwift_hint,
        "note": session.note,
        "ftp_watts": watts.ftp_watts,
        "message": watts.message,
        "segments": [asdict(s) for s in watts.segments],
    }


def serialize_event(ctx: EventContext | None) -> dict | None:
    """Event-Bezug des Tages als JSON; None ohne Event."""
    if ctx is None:
        return None
    return {
        "name": ctx.span.name,
        "priority": ctx.span.priority,
        "event_date": ctx.span.event_date.isoformat(),
        "label": ctx.label,
        "phase": ctx.phase,
        "days_to": ctx.days_to,
    }


def _serialize_imported(activity: ActivityRecord) -> dict:
    return {
        "icu_id": activity.icu_id,
        "name": activity.name,
        "type": activity.type,
        "is_ride": activity.is_ride,
        "is_run": activity.is_run,
        "is_strength": activity.is_strength,
        "minutes": activity.moving_seconds / 60 if activity.moving_seconds else None,
        "kilojoules": activity.joules / 1000 if activity.joules else None,
        "kcal": activity.kcal,
        "training_load": activity.training_load,
        "avg_watts": activity.avg_watts,
        "weighted_watts": activity.weighted_watts,
        "avg_hr": activity.avg_hr,
        "intensity": activity.intensity,
    }


def _slot_options(day: date, phase_id: str, week: int, spans: list[AdjustmentSpan], indoor_months: str) -> list[dict]:
    """Waehlbare Einheiten mit der Standarddauer des Tages (Erholungswoche, Indoor), ohne Override und Event."""
    options, seen = [], set()
    for slot in ALL_SLOTS:
        session = resolve_cycling(TrainingDay(day_date=day, cycling_slot=slot), phase_id, week, spans, [], indoor_months)
        if session is None or (session.title, session.minutes) in seen:
            continue
        seen.add((session.title, session.minutes))
        options.append(
            {"slot": slot, "title": session.title, "minutes": session.minutes, "adjustable": slot in ENDURANCE_SLOTS}
        )
    return options


def serialize_day(
    row: TrainingDay,
    profile: UserProfile,
    week_rows: list[TrainingDay],
    data: CalendarData,
    full: bool = True,
) -> dict:
    """Kalendertag als JSON; `full` ergaenzt Mobility, Slot-Auswahl und Ersatztage."""
    spans = data.spans
    kinds = active_kinds(row.day_date, spans)
    phase, week = phase_week(profile.program_start_date, row.day_date)
    started = row.day_date >= profile.program_start_date
    event_ctx = event_context(row.day_date, data.events)
    session = resolve_cycling(row, phase.phase_id, week, spans, data.events, profile.indoor_months)
    strength = (
        resolve_strength(
            row.strength_session,
            phase.phase_id,
            week,
            KIND_STRENGTH_REDUCED in kinds,
            profile.strength_focus,
            data.stages,
            data.swaps,
            profile.equipment_profile,
            profile.sport,
        )
        if row.strength_session and not strength_blocked(event_ctx)
        else None
    )
    week_plans = [day_plan(r) for r in week_rows]
    imported = data.imported(row.day_date)
    deload = is_deload_week(phase.phase_id, week) or (started and is_forced_deload(row.day_date, spans))
    result = {
        "date": row.day_date.isoformat(),
        "status": row.status,
        "note": row.note,
        "started": started,
        "sport": profile.sport,
        "phase": {"phase_id": phase.phase_id, "week_in_phase": week, "deload": deload},
        "adjustments": sorted(kinds),
        "event": serialize_event(event_ctx),
        "cycling": _serialize_cycling(session, data.ftp_watts) if session else None,
        "strength": asdict(strength) if strength else None,
        "actual": {
            "minutes": row.actual_minutes,
            "intensity": row.actual_intensity,
            "strength_done": row.actual_strength_done,
        },
        "imported": [_serialize_imported(a) for a in imported.activities] if imported else [],
        "warnings": [
            {"message": v.message, "blocking": v.blocking} for v in validate_week(week_plans) if v.day == row.day_date
        ],
    }
    if full:
        mobility = mobility_routine(profile.strength_focus, KIND_CORE_DAILY in kinds, double_day=bool(strength and session))
        result["mobility"] = [asdict(e) for e in mobility]
        result["slot_options"] = (
            _slot_options(row.day_date, phase.phase_id, week, spans, profile.indoor_months) if started else []
        )
        result["reschedule_options"] = (
            [d.isoformat() for d in suggest_reschedule(week_plans, row.day_date, date.today())]
            if row.status == STATUS_SKIPPED
            else []
        )
    return result
