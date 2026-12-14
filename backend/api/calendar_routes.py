"""API-Endpunkte fuer den Trainingskalender (Woche, Tag, Tauschen, Anpassen, Rueckmeldung)."""

import logging
import math
from dataclasses import asdict
from datetime import date, timedelta

from flask import Blueprint, Response, jsonify, request

from backend.engine.cycling_sessions import (
    ALL_SLOTS,
    ENDURANCE_SLOTS,
    CyclingSession,
    build_cycling_session,
    is_deload_week,
    session_watts,
)
from backend.engine.event_prep import SLOT_EVENT, EventContext, EventSpan, event_context, strength_blocked
from backend.engine.imported_training import ActivityRecord
from backend.engine.nutrition_calc import CyclingIntensity
from backend.engine.plan_adjustments import (
    KIND_CORE_DAILY,
    KIND_DELOAD,
    KIND_STRENGTH_REDUCED,
    AdjustmentSpan,
    active_kinds,
    is_forced_deload,
)
from backend.engine.strength_benchmarks import ExerciseStages, exercise_stages
from backend.engine.strength_sessions import mobility_routine
from backend.engine.week_plan import (
    STATUS_DONE,
    STATUS_MODIFIED,
    STATUS_PLANNED,
    STATUS_SKIPPED,
    STATUSES,
    DayPlan,
    default_day_plan,
    has_blocking,
    phase_week,
    resolve_strength,
    suggest_reschedule,
    swap_plans,
    validate_week,
    week_start,
)
from backend.engine.zwo_export import session_to_zwo
from backend.extensions import db
from backend.models.events import event_spans
from backend.models.exercise_swaps import exercise_swaps
from backend.models.plan_adjustments import PlanAdjustment, adjustment_spans
from backend.models.strength_benchmarks import current_benchmark
from backend.models.training_days import TrainingDay
from backend.models.user_profile import UserProfile
from backend.services.training_calendar import (
    deload_state,
    ensure_week,
    imported_day,
    latest_ftp,
    manual_deloads,
    next_tests,
    peek_week,
    push_best_effort,
    remaining_days,
    resolve_cycling,
)

logger = logging.getLogger(__name__)

calendar_bp = Blueprint("calendar", __name__, url_prefix="/api/calendar")

MAX_PLANNED_MINUTES = 600
MAX_NOTE_LENGTH = 200
SWAPPABLE_STATUSES = frozenset({STATUS_PLANNED, STATUS_SKIPPED})


def _day_plan(row: TrainingDay) -> DayPlan:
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


def _serialize_event(ctx: EventContext | None) -> dict | None:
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
    ftp_watts: int | None,
    full: bool = True,
    spans: list[AdjustmentSpan] | None = None,
    stages: ExerciseStages | None = None,
    events: list[EventSpan] | None = None,
) -> dict:
    """Kalendertag als JSON; `full` ergaenzt Mobility, Slot-Auswahl und Ersatztage."""
    spans = adjustment_spans() if spans is None else spans
    stages = exercise_stages(current_benchmark()) if stages is None else stages
    kinds = active_kinds(row.day_date, spans)
    phase, week = phase_week(profile.program_start_date, row.day_date)
    started = row.day_date >= profile.program_start_date
    events = event_spans() if events is None else events
    event_ctx = event_context(row.day_date, events)
    session = resolve_cycling(row, phase.phase_id, week, spans, events, profile.indoor_months)
    strength = (
        resolve_strength(
            row.strength_session,
            phase.phase_id,
            week,
            KIND_STRENGTH_REDUCED in kinds,
            profile.strength_focus,
            stages,
            exercise_swaps(),
            profile.equipment_profile,
            profile.sport,
        )
        if row.strength_session and not strength_blocked(event_ctx)
        else None
    )
    week_plans = [_day_plan(r) for r in week_rows]
    imported = imported_day(row.day_date)
    deload = is_deload_week(phase.phase_id, week) or (started and is_forced_deload(row.day_date, spans))
    result = {
        "date": row.day_date.isoformat(),
        "status": row.status,
        "note": row.note,
        "started": started,
        "sport": profile.sport,
        "phase": {"phase_id": phase.phase_id, "week_in_phase": week, "deload": deload},
        "adjustments": sorted(kinds),
        "event": _serialize_event(event_ctx),
        "cycling": _serialize_cycling(session, ftp_watts) if session else None,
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


def _serialize_week(profile: UserProfile, rows: list[TrainingDay]) -> dict:
    ftp_watts, spans, stages = latest_ftp(), adjustment_spans(), exercise_stages(current_benchmark())
    events = event_spans()
    return {
        "week_start": rows[0].day_date.isoformat(),
        "next_tests": next_tests(profile, date.today()),
        "deload": deload_state(profile, rows[0].day_date, spans),
        "days": [
            serialize_day(r, profile, rows, ftp_watts, full=False, spans=spans, stages=stages, events=events)
            for r in rows
        ],
    }


def _serialize_single(profile: UserProfile, day: date) -> dict:
    rows = ensure_week(profile, day)
    row = next(r for r in rows if r.day_date == day)
    return serialize_day(row, profile, rows, latest_ftp())


def _parse_date(value: str) -> date:
    return date.fromisoformat(value)


def _profile_or_error():
    profile = UserProfile.query.first()
    if profile is None:
        return None, (jsonify({"error": "kein Profil vorhanden"}), 404)
    return profile, None


def _violation_response(violations) -> tuple:
    blocking = [v.message for v in violations if v.blocking]
    return jsonify({"error": "Regelverstoss: " + " ".join(blocking), "violations": blocking}), 409


@calendar_bp.get("/week/<day>")
def get_week(day: str):
    """Woche (Mo–So) des Datums; fehlende Tage werden aus der Standardwoche erzeugt."""
    profile, error = _profile_or_error()
    if error:
        return error
    try:
        parsed = _parse_date(day)
    except ValueError:
        return jsonify({"error": "ungueltiges Datum, erwartet YYYY-MM-DD"}), 400
    return jsonify(_serialize_week(profile, ensure_week(profile, parsed))), 200


@calendar_bp.get("/month/<month>")
def get_month(month: str):
    """Monat als volle Wochen (Mo–So), je Tag wie in /week; schreibgeschuetzt (keine Tage werden angelegt)."""
    profile, error = _profile_or_error()
    if error:
        return error
    try:
        first = date.fromisoformat(f"{month}-01")
    except ValueError:
        return jsonify({"error": "ungueltiger Monat, erwartet YYYY-MM"}), 400
    last = (first + timedelta(days=31)).replace(day=1) - timedelta(days=1)
    weeks = []
    monday = week_start(first)
    while monday <= last:
        weeks.append(_serialize_week(profile, peek_week(profile, monday)))
        monday += timedelta(weeks=1)
    return jsonify({"month": month, "weeks": weeks}), 200


@calendar_bp.get("/day/<day>")
def get_day(day: str):
    """Ein Tag voll aufgeloest: Rad mit Watt, Kraft, Mobility, Hinweise, Auswahl fuer Anpassungen."""
    profile, error = _profile_or_error()
    if error:
        return error
    try:
        parsed = _parse_date(day)
    except ValueError:
        return jsonify({"error": "ungueltiges Datum, erwartet YYYY-MM-DD"}), 400
    return jsonify(_serialize_single(profile, parsed)), 200


@calendar_bp.get("/day/<day>/zwo")
def get_day_zwo(day: str):
    """Radeinheit des Tages als Zwift-Workout (.zwo) zum Herunterladen."""
    profile, error = _profile_or_error()
    if error:
        return error
    try:
        parsed = _parse_date(day)
    except ValueError:
        return jsonify({"error": "ungueltiges Datum, erwartet YYYY-MM-DD"}), 400
    row = next(r for r in ensure_week(profile, parsed) if r.day_date == parsed)
    phase, week = phase_week(profile.program_start_date, parsed)
    session = resolve_cycling(row, phase.phase_id, week, indoor_months=profile.indoor_months)
    if session is None or session.slot == SLOT_EVENT:
        return jsonify({"error": "an diesem Tag ist keine Radeinheit geplant"}), 404
    return Response(
        session_to_zwo(session),
        mimetype="application/xml",
        headers={"Content-Disposition": f'attachment; filename="{parsed.isoformat()}.zwo"'},
    )


@calendar_bp.post("/swap")
def swap_days():
    """Tauscht die geplanten Inhalte zweier Tage derselben Woche (Status bleibt beim Datum)."""
    profile, error = _profile_or_error()
    if error:
        return error
    payload = request.get_json(silent=True) or {}
    try:
        day_a, day_b = _parse_date(payload["date_a"]), _parse_date(payload["date_b"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "date_a und date_b (YYYY-MM-DD) erforderlich"}), 400
    if day_a == day_b or week_start(day_a) != week_start(day_b):
        return jsonify({"error": "nur zwei verschiedene Tage derselben Woche tauschbar"}), 400
    if min(day_a, day_b) < date.today():
        return jsonify({"error": "vergangene Tage können nicht getauscht werden"}), 400

    rows = ensure_week(profile, day_a)
    by_day = {r.day_date: r for r in rows}
    a, b = by_day[day_a], by_day[day_b]
    if a.status not in SWAPPABLE_STATUSES or b.status not in SWAPPABLE_STATUSES:
        return jsonify({"error": "erledigte Tage können nicht getauscht werden"}), 409
    violations = validate_week(swap_plans([_day_plan(r) for r in rows], day_a, day_b))
    if has_blocking(violations):
        return _violation_response(violations)

    for field in ("cycling_slot", "planned_minutes", "strength_session"):
        value_a, value_b = getattr(a, field), getattr(b, field)
        setattr(a, field, value_b)
        setattr(b, field, value_a)
    db.session.commit()
    push_best_effort(profile)
    return jsonify(_serialize_week(profile, rows)), 200


@calendar_bp.put("/day/<day>/plan")
def update_day_plan(day: str):
    """Passt die geplante Einheit an: Rad-Slot, Dauer (nur Ausdauerfahrten), Krafteinheit."""
    profile, error = _profile_or_error()
    if error:
        return error
    try:
        parsed = _parse_date(day)
    except ValueError:
        return jsonify({"error": "ungueltiges Datum, erwartet YYYY-MM-DD"}), 400
    if parsed < date.today() or parsed < profile.program_start_date:
        return jsonify({"error": "nur heutige und künftige Tage ab Programmstart anpassbar"}), 400
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "JSON-Objekt erwartet"}), 400

    rows = ensure_week(profile, parsed)
    row = next(r for r in rows if r.day_date == parsed)
    if row.status != STATUS_PLANNED:
        return jsonify({"error": "nur geplante Tage anpassbar (Absage zuerst rückgängig machen)"}), 409

    phase, week = phase_week(profile.program_start_date, parsed)
    slot = payload.get("cycling_slot", row.cycling_slot)
    if slot is not None and (slot not in ALL_SLOTS or build_cycling_session(slot, phase.phase_id, week) is None):
        return jsonify({"error": f"Einheit '{slot}' gibt es in dieser Phase nicht"}), 400
    if "planned_minutes" in payload:
        minutes = payload["planned_minutes"]
    else:
        minutes = row.planned_minutes if slot == row.cycling_slot else None
    if minutes is not None:
        if slot not in ENDURANCE_SLOTS:
            return jsonify({"error": "Dauer nur bei Ausdauerfahrten (Grundlage, lang, Rekom) anpassbar"}), 400
        if isinstance(minutes, bool) or not isinstance(minutes, (int, float)) or not math.isfinite(minutes):
            return jsonify({"error": "planned_minutes muss eine Zahl sein"}), 400
        if not 0 < minutes <= MAX_PLANNED_MINUTES:
            return jsonify({"error": f"planned_minutes muss zwischen 1 und {MAX_PLANNED_MINUTES} liegen"}), 400
    strength = payload.get("strength_session", row.strength_session)
    if strength not in (None, "A", "B"):
        return jsonify({"error": "strength_session muss 'A', 'B' oder null sein"}), 400

    plans = [
        DayPlan(r.day_date, slot, strength, r.status) if r is row else _day_plan(r) for r in rows
    ]
    violations = validate_week(plans)
    if has_blocking(violations):
        return _violation_response(violations)

    row.cycling_slot, row.planned_minutes, row.strength_session = slot, minutes, strength
    db.session.commit()
    push_best_effort(profile)
    return jsonify(serialize_day(row, profile, rows, latest_ftp())), 200


@calendar_bp.patch("/day/<day>")
def update_day_status(day: str):
    """Rueckmeldung bzw. Absage: status planned | done | modified | skipped."""
    profile, error = _profile_or_error()
    if error:
        return error
    try:
        parsed = _parse_date(day)
    except ValueError:
        return jsonify({"error": "ungueltiges Datum, erwartet YYYY-MM-DD"}), 400
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or payload.get("status") not in STATUSES:
        return jsonify({"error": f"status muss einer von {', '.join(STATUSES)} sein"}), 400
    status = payload["status"]
    if status in (STATUS_DONE, STATUS_MODIFIED) and parsed > date.today():
        return jsonify({"error": "künftige Tage können nur abgesagt werden"}), 400

    note = payload.get("note")
    if note is not None and (not isinstance(note, str) or len(note) > MAX_NOTE_LENGTH):
        return jsonify({"error": f"note: Text mit max. {MAX_NOTE_LENGTH} Zeichen"}), 400
    actual_minutes = payload.get("actual_minutes")
    if actual_minutes is not None and (
        isinstance(actual_minutes, bool)
        or not isinstance(actual_minutes, (int, float))
        or not 0 <= actual_minutes <= MAX_PLANNED_MINUTES
    ):
        return jsonify({"error": f"actual_minutes muss zwischen 0 und {MAX_PLANNED_MINUTES} liegen"}), 400
    if status == STATUS_MODIFIED and actual_minutes is None:
        return jsonify({"error": "bei 'modified' ist actual_minutes erforderlich"}), 400
    actual_intensity = payload.get("actual_intensity")
    if actual_intensity is not None and actual_intensity not in {i.value for i in CyclingIntensity}:
        return jsonify({"error": "ungueltige actual_intensity"}), 400
    strength_done = payload.get("actual_strength_done")
    if strength_done is not None and not isinstance(strength_done, bool):
        return jsonify({"error": "actual_strength_done muss true/false sein"}), 400

    rows = ensure_week(profile, parsed)
    row = next(r for r in rows if r.day_date == parsed)
    row.status = status
    row.note = note
    if status in (STATUS_DONE, STATUS_MODIFIED):
        row.actual_minutes, row.actual_intensity, row.actual_strength_done = actual_minutes, actual_intensity, strength_done
    else:
        row.actual_minutes = row.actual_intensity = row.actual_strength_done = None
    db.session.commit()
    if parsed >= date.today():
        push_best_effort(profile)
    return jsonify(serialize_day(row, profile, rows, latest_ftp())), 200


@calendar_bp.post("/week/<day>/reset")
def reset_week(day: str):
    """Setzt heutige und kuenftige, nicht erledigte Tage der Woche auf die Standardwoche zurueck."""
    profile, error = _profile_or_error()
    if error:
        return error
    try:
        parsed = _parse_date(day)
    except ValueError:
        return jsonify({"error": "ungueltiges Datum, erwartet YYYY-MM-DD"}), 400
    rows = ensure_week(profile, parsed)
    today = date.today()
    for row in rows:
        if row.day_date < today or row.status not in SWAPPABLE_STATUSES:
            continue
        row.cycling_slot, row.strength_session = default_day_plan(profile.program_start_date, row.day_date, profile.rest_weekday, profile.sport)
        row.planned_minutes = row.note = None
        row.status = STATUS_PLANNED
    db.session.commit()
    push_best_effort(profile)
    return jsonify(_serialize_week(profile, rows)), 200


@calendar_bp.post("/week/<day>/deload")
def start_deload(day: str):
    """Startet eine Erholungswoche fuer die Woche des Datums, ab heute bis Sonntag."""
    profile, error = _profile_or_error()
    if error:
        return error
    try:
        parsed = _parse_date(day)
    except ValueError:
        return jsonify({"error": "ungueltiges Datum, erwartet YYYY-MM-DD"}), 400
    days = remaining_days(profile, parsed)
    if not days:
        return jsonify({"error": "nur für die laufende oder eine künftige Woche möglich"}), 400
    if not deload_state(profile, parsed, adjustment_spans())["can_start"]:
        return jsonify({"error": "in dieser Woche ist bereits eine Erholungswoche aktiv"}), 409
    db.session.add(PlanAdjustment(
        kind=KIND_DELOAD, start_date=days[0], end_date=days[-1], label="Erholungswoche (manuell)",
    ))
    db.session.commit()
    push_best_effort(profile)
    return jsonify(_serialize_week(profile, ensure_week(profile, parsed))), 200


@calendar_bp.delete("/week/<day>/deload")
def stop_deload(day: str):
    """Beendet die von Hand gestartete Erholungswoche; vergangene Tage bleiben gekuerzt."""
    profile, error = _profile_or_error()
    if error:
        return error
    try:
        parsed = _parse_date(day)
    except ValueError:
        return jsonify({"error": "ungueltiges Datum, erwartet YYYY-MM-DD"}), 400
    adjustments = manual_deloads(remaining_days(profile, parsed))
    if not adjustments:
        return jsonify({"error": "keine selbst gestartete Erholungswoche in dieser Woche"}), 404
    today = date.today()
    for adjustment in adjustments:
        if adjustment.start_date < today:
            adjustment.end_date = today - timedelta(days=1)
        else:
            db.session.delete(adjustment)
    db.session.commit()
    push_best_effort(profile)
    return jsonify(_serialize_week(profile, ensure_week(profile, parsed))), 200
