"""API-Endpunkte fuer den Trainingskalender (Woche, Tag, Tauschen, Anpassen, Rueckmeldung)."""

import logging
import math
from dataclasses import asdict, dataclass
from datetime import date, timedelta

from flask import Blueprint, Response, jsonify, request
from sqlalchemy.exc import IntegrityError

from backend.engine.cycling_sessions import (
    ALL_SLOTS,
    ENDURANCE_SLOTS,
    SLOT_FTP_TEST,
    CyclingSession,
    adjust_duration,
    build_cycling_session,
    is_deload_week,
    session_watts,
)
from backend.engine.event_prep import (
    SLOT_EVENT,
    EventContext,
    EventSpan,
    apply_event_to_session,
    event_context,
    strength_blocked,
)
from backend.engine.imported_training import ActivityRecord, ImportedDay, summarize_day
from backend.engine.nutrition_calc import CyclingIntensity
from backend.engine.plan_adjustments import (
    KIND_CORE_DAILY,
    KIND_DELOAD,
    KIND_STRENGTH_REDUCED,
    AdjustmentSpan,
    active_kinds,
    apply_deload,
    is_forced_deload,
)
from backend.engine.strength_benchmarks import ExerciseStages, exercise_stages, next_due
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
from backend.integrations.intervals_icu import IcuError, PushResult, configured_client, push_workouts
from backend.models.events import event_spans
from backend.models.exercise_swaps import exercise_swaps
from backend.models.ftp_tests import FtpTest
from backend.models.intervals import imported_records
from backend.models.plan_adjustments import PlanAdjustment, adjustment_spans
from backend.models.strength_benchmarks import StrengthBenchmark, current_benchmark
from backend.models.training_days import TrainingDay
from backend.models.user_profile import UserProfile

logger = logging.getLogger(__name__)

calendar_bp = Blueprint("calendar", __name__, url_prefix="/api/calendar")

MAX_PLANNED_MINUTES = 600
MAX_NOTE_LENGTH = 200
SWAPPABLE_STATUSES = frozenset({STATUS_PLANNED, STATUS_SKIPPED})
PUSH_WINDOW_DAYS = 7  # intervals.icu laedt die Workouts der naechsten Woche zu Zwift


@dataclass
class TrainingParams:
    """Trainingsparameter eines Tages fuer die Ernaehrungsberechnung (geplant oder Ist)."""

    cycling_minutes: float
    cycling_intensity: CyclingIntensity | None
    strength_sessions: int
    cycling_kcal: float | None = None  # gemessen (kJ/Garmin) statt MET-Schaetzung
    source: str = "plan"  # plan | manual | intervals


def ensure_week(profile: UserProfile, day: date) -> list[TrainingDay]:
    """Liefert die 7 Tage der Woche von `day`; fehlende Tage werden aus der Standardwoche angelegt.

    Args:
        profile: Nutzerprofil (Programmstart).
        day: beliebiges Datum der Woche.

    Returns:
        TrainingDay-Zeilen Montag bis Sonntag.
    """
    monday = week_start(day)
    sunday = monday + timedelta(days=6)
    rows = {
        r.day_date: r
        for r in TrainingDay.query.filter(TrainingDay.day_date >= monday, TrainingDay.day_date <= sunday).all()
    }
    created = False
    for offset in range(7):
        current = monday + timedelta(days=offset)
        if current not in rows:
            slot, strength = default_day_plan(profile.program_start_date, current, profile.rest_weekday, profile.sport)
            rows[current] = TrainingDay(day_date=current, cycling_slot=slot, strength_session=strength)
            db.session.add(rows[current])
            created = True
    if created:
        try:
            db.session.commit()
        except IntegrityError:  # paralleler Request (Tag + Woche) hat dieselben Tage gerade angelegt
            db.session.rollback()
            return ensure_week(profile, day)
    return [rows[monday + timedelta(days=offset)] for offset in range(7)]


def peek_week(profile: UserProfile, day: date) -> list[TrainingDay]:
    """Wie ensure_week, schreibt aber nichts: fehlende Tage sind transiente Standardtage (nicht in der Session).

    Fuer reine Anzeigen (Monatsuebersicht), damit Blaettern keine fernen Wochen in der DB festschreibt.
    """
    monday = week_start(day)
    rows = {
        r.day_date: r
        for r in TrainingDay.query.filter(TrainingDay.day_date >= monday, TrainingDay.day_date <= monday + timedelta(days=6)).all()
    }
    week = []
    for offset in range(7):
        current = monday + timedelta(days=offset)
        if current not in rows:
            slot, strength = default_day_plan(profile.program_start_date, current, profile.rest_weekday, profile.sport)
            rows[current] = TrainingDay(day_date=current, cycling_slot=slot, strength_session=strength, status=STATUS_PLANNED)
        week.append(rows[current])
    return week


def _day_plan(row: TrainingDay) -> DayPlan:
    return DayPlan(row.day_date, row.cycling_slot, row.strength_session, row.status)


def resolve_cycling(
    row: TrainingDay,
    phase_id: str,
    week: int,
    spans: list[AdjustmentSpan] | None = None,
    events: list[EventSpan] | None = None,
) -> CyclingSession | None:
    """Rad-Einheit eines Kalendertags inklusive Erholungswoche, Dauer-Override und Event-Vorbereitung.

    Args:
        row: Kalendertag.
        phase_id: Phase des Tages.
        week: Woche in der Phase.
        spans: bestaetigte Anpassungen; None = aus der DB laden.
        events: Events; None = aus der DB laden.

    Returns:
        Die Einheit oder None ohne Rad.
    """
    events = event_spans() if events is None else events
    ctx = event_context(row.day_date, events)
    session = None
    if row.cycling_slot is not None:
        spans = adjustment_spans() if spans is None else spans
        session = build_cycling_session(row.cycling_slot, phase_id, week)
        if session is not None and is_forced_deload(row.day_date, spans) and not is_deload_week(phase_id, week):
            session = apply_deload(session)
        if session is not None and row.planned_minutes is not None:
            session = adjust_duration(session, row.planned_minutes)
    return apply_event_to_session(session, ctx)


def imported_day(day: date, weight_kg: float | None = None) -> ImportedDay | None:
    """Zusammenfassung der aus intervals.icu importierten Aktivitaeten eines Tages, None ohne Import.

    Args:
        day: Datum.
        weight_kg: aktuelles Gewicht fuer die MET-Schaetzung von Fahrten ohne Leistungsmesser.
    """
    records = imported_records(day, day).get(day)
    return summarize_day(records, weight_kg) if records else None


def _manual_or_planned_params(row: TrainingDay, session: CyclingSession | None) -> TrainingParams:
    planned_strength = 1 if row.strength_session else 0
    if row.status == STATUS_SKIPPED:
        return TrainingParams(0.0, None, 0, source="manual")
    if row.status in (STATUS_DONE, STATUS_MODIFIED):
        minutes = row.actual_minutes if row.actual_minutes is not None else (session.minutes if session else 0.0)
        if row.actual_intensity is not None:
            intensity = CyclingIntensity(row.actual_intensity)
        else:
            intensity = session.intensity if session else (CyclingIntensity.MODERAT_BASE if minutes else None)
        strength = planned_strength if row.actual_strength_done is None else int(row.actual_strength_done)
        return TrainingParams(minutes, intensity if minutes else None, strength, source="manual")
    if session is None:
        return TrainingParams(0.0, None, planned_strength)
    return TrainingParams(session.minutes, session.intensity, planned_strength)


def training_params(
    row: TrainingDay, session: CyclingSession | None, imported: ImportedDay | None = None
) -> TrainingParams:
    """Parameter fuer die kcal-Berechnung.

    Reihenfolge: Import aus intervals.icu vor manueller Rueckmeldung (done/modified/skipped) vor Plan.
    Vergangene Tage mit Import gelten vollstaendig als Ist; heute ersetzt der Import nur die bereits
    importierten Teile (eine geplante Abendfahrt bleibt geplant, wenn morgens nur Kraft importiert ist).
    """
    base = _manual_or_planned_params(row, session)
    if imported is None or not imported.has_training:
        return base
    if row.day_date < date.today():
        return TrainingParams(
            imported.endurance_minutes,
            imported.endurance_intensity,
            int(imported.strength_done),
            cycling_kcal=imported.endurance_kcal,
            source="intervals",
        )
    if imported.endurance_minutes > 0:
        minutes, intensity, kcal = imported.endurance_minutes, imported.endurance_intensity, imported.endurance_kcal
    else:
        minutes, intensity, kcal = base.cycling_minutes, base.cycling_intensity, None
    strength = max(base.strength_sessions, int(imported.strength_done))
    return TrainingParams(minutes, intensity, strength, cycling_kcal=kcal, source="intervals")


def _latest_ftp() -> int | None:
    ftp_test = FtpTest.query.order_by(FtpTest.test_date.desc(), FtpTest.created_at.desc()).first()
    return ftp_test.ftp_watts if ftp_test else None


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


def _slot_options(phase_id: str, week: int) -> list[dict]:
    options, seen = [], set()
    for slot in ALL_SLOTS:
        session = build_cycling_session(slot, phase_id, week)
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
    session = resolve_cycling(row, phase.phase_id, week, spans, events)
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
        result["slot_options"] = _slot_options(phase.phase_id, week) if started else []
        result["reschedule_options"] = (
            [d.isoformat() for d in suggest_reschedule(week_plans, row.day_date, date.today())]
            if row.status == STATUS_SKIPPED
            else []
        )
    return result


TESTS_LOOKAHEAD_DAYS = 400


def next_tests(profile: UserProfile, today: date) -> dict:
    """Naechste Test-Termine fuer die Wochenansicht.

    ftp: naechster geplanter FTP-Test-Slot ab heute (gespeicherte Tage vor Standardplan; abgesagte zaehlen nicht).
    benchmark: Faelligkeit des Kraft-Benchmarks und der erste Radtag ab dann (das Review meldet ihn an Radtagen).

    Returns:
        {"ftp": {"date", "last_test"}, "benchmark": {"due", "date", "last_test"}}; Daten als ISO oder None.
    """
    stored = {r.day_date: r for r in TrainingDay.query.filter(TrainingDay.day_date >= today).all()}

    def slot_on(day: date) -> str | None:
        row = stored.get(day)
        if row is not None:
            return None if row.status == STATUS_SKIPPED else row.cycling_slot
        return default_day_plan(profile.program_start_date, day, profile.rest_weekday, profile.sport)[0]

    last_ftp = db.session.query(db.func.max(FtpTest.test_date)).scalar()
    last_benchmark = db.session.query(db.func.max(StrengthBenchmark.test_date)).scalar()
    due = next_due(last_benchmark, profile.benchmark_interval_weeks, today)
    ftp_day = benchmark_day = None
    for offset in range(TESTS_LOOKAHEAD_DAYS):
        day = today + timedelta(days=offset)
        slot = slot_on(day)
        if ftp_day is None and slot == SLOT_FTP_TEST:
            ftp_day = day
        if benchmark_day is None and slot and day >= due and day >= profile.program_start_date:
            benchmark_day = day
        if ftp_day and benchmark_day:
            break
    iso = lambda value: value.isoformat() if value else None  # noqa: E731
    return {
        "ftp": {"date": iso(ftp_day), "last_test": iso(last_ftp)},
        "benchmark": {"due": iso(due), "date": iso(benchmark_day), "last_test": iso(last_benchmark)},
    }


def _remaining_days(profile: UserProfile, day: date) -> list[date]:
    """Tage der Woche von `day` ab heute und ab Programmstart; leer fuer vergangene Wochen."""
    monday = week_start(day)
    first = max(monday, date.today(), profile.program_start_date)
    return [first + timedelta(days=i) for i in range((monday + timedelta(days=6) - first).days + 1)]


def _manual_deloads(days: list[date]) -> list[PlanAdjustment]:
    """Von Hand gestartete Erholungswochen (ohne Review-Befund), die einen der Tage abdecken."""
    manual = PlanAdjustment.query.filter_by(kind=KIND_DELOAD, finding_key=None).all()
    return [a for a in manual if any(a.to_span().covers(d) for d in days)]


def _deload_state(profile: UserProfile, day: date, spans: list[AdjustmentSpan]) -> dict[str, bool]:
    """Ob fuer die Woche von `day` eine Erholungswoche gestartet bzw. beendet werden kann."""
    days = _remaining_days(profile, day)
    blocked = any(
        is_deload_week(phase.phase_id, week) or is_forced_deload(d, spans)
        for d in days
        for phase, week in [phase_week(profile.program_start_date, d)]
    )
    return {"can_start": bool(days) and not blocked, "can_stop": bool(_manual_deloads(days))}


def _serialize_week(profile: UserProfile, rows: list[TrainingDay]) -> dict:
    ftp_watts, spans, stages = _latest_ftp(), adjustment_spans(), exercise_stages(current_benchmark())
    events = event_spans()
    return {
        "week_start": rows[0].day_date.isoformat(),
        "next_tests": next_tests(profile, date.today()),
        "deload": _deload_state(profile, rows[0].day_date, spans),
        "days": [
            serialize_day(r, profile, rows, ftp_watts, full=False, spans=spans, stages=stages, events=events)
            for r in rows
        ],
    }


def _serialize_single(profile: UserProfile, day: date) -> dict:
    rows = ensure_week(profile, day)
    row = next(r for r in rows if r.day_date == day)
    return serialize_day(row, profile, rows, _latest_ftp())


def planned_sessions(profile: UserProfile, today: date, days: int = PUSH_WINDOW_DAYS) -> dict[date, CyclingSession | None]:
    """Geplante Radeinheiten ab heute fuer den Workout-Push.

    Abgesagte Tage und Tage ohne Rad liefern None (Workout wird entfernt); erledigte Tage und Tage
    vor Programmstart fehlen (werden nicht angefasst).
    """
    spans, events = adjustment_spans(), event_spans()
    rows = {r.day_date: r for d in (today, today + timedelta(days=days - 1)) for r in ensure_week(profile, d)}
    result: dict[date, CyclingSession | None] = {}
    for offset in range(days):
        current = today + timedelta(days=offset)
        row = rows[current]
        if current < profile.program_start_date or row.status in (STATUS_DONE, STATUS_MODIFIED):
            continue
        if row.status == STATUS_SKIPPED:
            result[current] = None
            continue
        phase, week = phase_week(profile.program_start_date, current)
        session = resolve_cycling(row, phase.phase_id, week, spans, events)
        # der Eventtag hat kein Zwift-Workout (Dauer/Intensitaet nur fuer kcal und Fueling)
        result[current] = None if session is not None and session.slot == SLOT_EVENT else session
    return result


def push_planned_workouts(profile: UserProfile) -> PushResult | None:
    """Schickt die Workouts der naechsten 7 Tage an intervals.icu; None ohne konfigurierten Key.

    Raises:
        IcuError: bei Fehlern der API.
    """
    client = configured_client()
    if client is None:
        return None
    return push_workouts(client, planned_sessions(profile, date.today()))


def _push_best_effort(profile: UserProfile) -> None:
    """Push nach einer Kalender-Aenderung; ein API-Fehler darf die Aenderung nicht scheitern lassen."""
    try:
        push_planned_workouts(profile)
    except IcuError:
        pass  # in push_workouts geloggt und als last_push_error gespeichert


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
    session = resolve_cycling(row, phase.phase_id, week)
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
    _push_best_effort(profile)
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
    _push_best_effort(profile)
    return jsonify(serialize_day(row, profile, rows, _latest_ftp())), 200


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
        _push_best_effort(profile)
    return jsonify(serialize_day(row, profile, rows, _latest_ftp())), 200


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
    _push_best_effort(profile)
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
    days = _remaining_days(profile, parsed)
    if not days:
        return jsonify({"error": "nur für die laufende oder eine künftige Woche möglich"}), 400
    if not _deload_state(profile, parsed, adjustment_spans())["can_start"]:
        return jsonify({"error": "in dieser Woche ist bereits eine Erholungswoche aktiv"}), 409
    db.session.add(PlanAdjustment(
        kind=KIND_DELOAD, start_date=days[0], end_date=days[-1], label="Erholungswoche (manuell)",
    ))
    db.session.commit()
    _push_best_effort(profile)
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
    adjustments = _manual_deloads(_remaining_days(profile, parsed))
    if not adjustments:
        return jsonify({"error": "keine selbst gestartete Erholungswoche in dieser Woche"}), 404
    today = date.today()
    for adjustment in adjustments:
        if adjustment.start_date < today:
            adjustment.end_date = today - timedelta(days=1)
        else:
            db.session.delete(adjustment)
    db.session.commit()
    _push_best_effort(profile)
    return jsonify(_serialize_week(profile, ensure_week(profile, parsed))), 200
