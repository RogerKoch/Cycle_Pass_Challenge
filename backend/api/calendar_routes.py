"""API-Endpunkte fuer den Trainingskalender (Woche, Tag, Tauschen, Anpassen, Rueckmeldung)."""

import logging
import math
from datetime import date, timedelta

from flask import Blueprint, Response, jsonify, request

from backend.api.common import parse_day, require_profile
from backend.engine.cycling_sessions import ALL_SLOTS, ENDURANCE_SLOTS, build_cycling_session
from backend.engine.event_prep import SLOT_EVENT
from backend.engine.nutrition_calc import CyclingIntensity
from backend.engine.plan_adjustments import KIND_DELOAD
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
    swap_plans,
    validate_week,
    week_start,
)
from backend.engine.zwo_export import session_to_zwo
from backend.extensions import db
from backend.models.plan_adjustments import PlanAdjustment, adjustment_spans
from backend.models.training_days import TrainingDay
from backend.models.user_profile import UserProfile
from backend.services.calendar_view import day_plan, serialize_day
from backend.services.training_calendar import (
    CalendarData,
    deload_state,
    ensure_week,
    load_calendar_data,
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


def _week_dict(profile: UserProfile, rows: list[TrainingDay], data: CalendarData, tests: dict) -> dict:
    return {
        "week_start": rows[0].day_date.isoformat(),
        "next_tests": tests,
        "deload": deload_state(profile, rows[0].day_date, data.spans),
        "days": [serialize_day(r, profile, rows, data, full=False) for r in rows],
    }


def _serialize_week(profile: UserProfile, rows: list[TrainingDay]) -> dict:
    data = load_calendar_data(rows[0].day_date, rows[-1].day_date)
    return _week_dict(profile, rows, data, next_tests(profile, date.today()))


def _serialize_single(profile: UserProfile, day: date) -> dict:
    rows = ensure_week(profile, day)
    row = next(r for r in rows if r.day_date == day)
    return serialize_day(row, profile, rows, load_calendar_data(day, day))


def _violation_response(violations) -> tuple:
    blocking = [v.message for v in violations if v.blocking]
    return jsonify({"error": "Regelverstoss: " + " ".join(blocking), "violations": blocking}), 409


@calendar_bp.get("/week/<day>")
def get_week(day: str):
    """Woche (Mo–So) des Datums; fehlende Tage werden aus der Standardwoche erzeugt."""
    profile = require_profile()
    parsed = parse_day(day)
    return jsonify(_serialize_week(profile, ensure_week(profile, parsed))), 200


@calendar_bp.get("/month/<month>")
def get_month(month: str):
    """Monat als volle Wochen (Mo–So), je Tag wie in /week; schreibgeschuetzt (keine Tage werden angelegt)."""
    profile = require_profile()
    try:
        first = date.fromisoformat(f"{month}-01")
    except ValueError:
        return jsonify({"error": "ungueltiger Monat, erwartet YYYY-MM"}), 400
    last = (first + timedelta(days=31)).replace(day=1) - timedelta(days=1)
    data, tests = load_calendar_data(first, last), next_tests(profile, date.today())
    weeks = []
    monday = week_start(first)
    while monday <= last:
        weeks.append(_week_dict(profile, peek_week(profile, monday, data.rows), data, tests))
        monday += timedelta(weeks=1)
    return jsonify({"month": month, "weeks": weeks}), 200


@calendar_bp.get("/day/<day>")
def get_day(day: str):
    """Ein Tag voll aufgeloest: Rad mit Watt, Kraft, Mobility, Hinweise, Auswahl fuer Anpassungen."""
    profile = require_profile()
    parsed = parse_day(day)
    return jsonify(_serialize_single(profile, parsed)), 200


@calendar_bp.get("/day/<day>/zwo")
def get_day_zwo(day: str):
    """Radeinheit des Tages als Zwift-Workout (.zwo) zum Herunterladen."""
    profile = require_profile()
    parsed = parse_day(day)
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
    profile = require_profile()
    payload = request.get_json(silent=True) or {}
    try:
        day_a, day_b = date.fromisoformat(payload["date_a"]), date.fromisoformat(payload["date_b"])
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
    violations = validate_week(swap_plans([day_plan(r) for r in rows], day_a, day_b))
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
    profile = require_profile()
    parsed = parse_day(day)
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
        DayPlan(r.day_date, slot, strength, r.status) if r is row else day_plan(r) for r in rows
    ]
    violations = validate_week(plans)
    if has_blocking(violations):
        return _violation_response(violations)

    row.cycling_slot, row.planned_minutes, row.strength_session = slot, minutes, strength
    db.session.commit()
    push_best_effort(profile)
    return jsonify(serialize_day(row, profile, rows, load_calendar_data(parsed, parsed))), 200


@calendar_bp.patch("/day/<day>")
def update_day_status(day: str):
    """Rueckmeldung bzw. Absage: status planned | done | modified | skipped."""
    profile = require_profile()
    parsed = parse_day(day)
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
    return jsonify(serialize_day(row, profile, rows, load_calendar_data(parsed, parsed))), 200


@calendar_bp.post("/week/<day>/reset")
def reset_week(day: str):
    """Setzt heutige und kuenftige, nicht erledigte Tage der Woche auf die Standardwoche zurueck."""
    profile = require_profile()
    parsed = parse_day(day)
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
    profile = require_profile()
    parsed = parse_day(day)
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
    profile = require_profile()
    parsed = parse_day(day)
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
