"""Trainingskalender mit DB-Zugriff: Wochen anlegen, Rad-Einheit aufloesen, kcal-Parameter, Tests, Workout-Push.

Genutzt von den Kalender-, Plan-, Review- und intervals-Routen; die Routen parsen und serialisieren nur noch.
"""

from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy.exc import IntegrityError

from backend.engine.cycling_sessions import (
    SLOT_FTP_TEST,
    CyclingSession,
    adjust_duration,
    apply_indoor,
    build_cycling_session,
    is_deload_week,
    is_indoor_month,
)
from backend.engine.event_prep import SLOT_EVENT, EventSpan, apply_event_to_session, event_context
from backend.engine.imported_training import ActivityRecord, ImportedDay, summarize_day
from backend.engine.nutrition_calc import CyclingIntensity, fueling_intensity
from backend.engine.plan_adjustments import KIND_DELOAD, AdjustmentSpan, apply_deload, is_forced_deload
from backend.engine.strength_benchmarks import ExerciseStages, exercise_stages, next_due
from backend.engine.week_plan import (
    STATUS_DONE,
    STATUS_MODIFIED,
    STATUS_PLANNED,
    STATUS_SKIPPED,
    default_day_plan,
    phase_week,
    week_start,
)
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


PUSH_WINDOW_DAYS = 7  # intervals.icu laedt die Workouts der naechsten Woche zu Zwift


@dataclass
class TrainingParams:
    """Trainingsparameter eines Tages fuer die Ernaehrungsberechnung (geplant oder Ist)."""

    cycling_minutes: float
    cycling_intensity: CyclingIntensity | None
    strength_sessions: int
    cycling_kcal: float | None = None  # gemessen (kJ/Garmin) statt MET-Schaetzung
    source: str = "plan"  # plan | manual | intervals
    fueling_intensity: CyclingIntensity | None = None  # fuer die Verpflegung: hart, wenn Plan oder Messung hart

    def __post_init__(self) -> None:
        if self.fueling_intensity is None:
            self.fueling_intensity = self.cycling_intensity


@dataclass
class CalendarData:
    """Einmal geladene Daten, um beliebig viele Tage eines Zeitraums ohne weitere Abfragen aufzuloesen."""

    rows: dict[date, TrainingDay]  # gespeicherte Tage der vollen Wochen
    records: dict[date, list[ActivityRecord]]  # importierte Aktivitaeten
    ftp_watts: int | None
    spans: list[AdjustmentSpan]
    events: list[EventSpan]
    stages: ExerciseStages
    swaps: dict[str, str]

    def imported(self, day: date, weight_kg: float | None = None) -> ImportedDay | None:
        """Wie imported_day, aus den geladenen Aktivitaeten."""
        records = self.records.get(day)
        return summarize_day(records, weight_kg) if records else None


def load_calendar_data(first: date, last: date) -> CalendarData:
    """Laedt die Kalenderdaten der vollen Wochen von `first` bis `last` (nur lesend)."""
    monday, sunday = week_start(first), week_start(last) + timedelta(days=6)
    return CalendarData(
        rows=_stored_days(monday, sunday),
        records=imported_records(monday, sunday),
        ftp_watts=latest_ftp(),
        spans=adjustment_spans(),
        events=event_spans(),
        stages=exercise_stages(current_benchmark()),
        swaps=exercise_swaps(),
    )


def _stored_days(first: date, last: date) -> dict[date, TrainingDay]:
    rows = TrainingDay.query.filter(TrainingDay.day_date >= first, TrainingDay.day_date <= last).all()
    return {r.day_date: r for r in rows}


def ensure_week(profile: UserProfile, day: date) -> list[TrainingDay]:
    """Liefert die 7 Tage der Woche von `day`; fehlende Tage werden aus der Standardwoche angelegt.

    Args:
        profile: Nutzerprofil (Programmstart).
        day: beliebiges Datum der Woche.

    Returns:
        TrainingDay-Zeilen Montag bis Sonntag.
    """
    monday = week_start(day)
    rows = _stored_days(monday, monday + timedelta(days=6))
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


def peek_week(
    profile: UserProfile, day: date, stored: dict[date, TrainingDay] | None = None
) -> list[TrainingDay]:
    """Wie ensure_week, schreibt aber nichts: fehlende Tage sind transiente Standardtage (nicht in der Session).

    Fuer reine Anzeigen (Monatsuebersicht), damit Blaettern keine fernen Wochen in der DB festschreibt.
    `stored`: bereits geladene Tage der Woche (CalendarData.rows); None = aus der DB laden.
    """
    monday = week_start(day)
    rows = _stored_days(monday, monday + timedelta(days=6)) if stored is None else stored
    week = []
    for offset in range(7):
        current = monday + timedelta(days=offset)
        row = rows.get(current)
        if row is None:
            slot, strength = default_day_plan(profile.program_start_date, current, profile.rest_weekday, profile.sport)
            row = TrainingDay(day_date=current, cycling_slot=slot, strength_session=strength, status=STATUS_PLANNED)
        week.append(row)
    return week


def resolve_cycling(
    row: TrainingDay,
    phase_id: str,
    week: int,
    spans: list[AdjustmentSpan] | None = None,
    events: list[EventSpan] | None = None,
    indoor_months: str | None = None,
) -> CyclingSession | None:
    """Rad-Einheit eines Kalendertags inklusive Erholungswoche, Indoor-Kuerzung, Dauer-Override und Event-Vorbereitung.

    Args:
        row: Kalendertag.
        phase_id: Phase des Tages.
        week: Woche in der Phase.
        spans: bestaetigte Anpassungen; None = aus der DB laden.
        events: Events; None = aus der DB laden.
        indoor_months: Indoor-Monate des Profils (CSV); None = aus der DB laden.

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
            session = adjust_duration(session, row.planned_minutes)  # manuelle Dauer geht vor der Indoor-Kuerzung
        elif session is not None:
            months = _indoor_months() if indoor_months is None else indoor_months
            if is_indoor_month(row.day_date, months):
                session = apply_indoor(session)
    return apply_event_to_session(session, ctx)


def _indoor_months() -> str:
    """Indoor-Monate des Profils (CSV); ohne Profil keine Kuerzung."""
    profile = UserProfile.query.first()
    return profile.indoor_months if profile is not None else ""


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
            fueling_intensity=fueling_intensity(base.cycling_intensity, imported.endurance_intensity),
        )
    if imported.endurance_minutes > 0:
        minutes, intensity, kcal = imported.endurance_minutes, imported.endurance_intensity, imported.endurance_kcal
    else:
        minutes, intensity, kcal = base.cycling_minutes, base.cycling_intensity, None
    strength = max(base.strength_sessions, int(imported.strength_done))
    return TrainingParams(minutes, intensity, strength, cycling_kcal=kcal, source="intervals",
                          fueling_intensity=fueling_intensity(base.cycling_intensity, intensity))


def latest_ftp() -> int | None:
    ftp_test = FtpTest.query.order_by(FtpTest.test_date.desc(), FtpTest.created_at.desc()).first()
    return ftp_test.ftp_watts if ftp_test else None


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


def remaining_days(profile: UserProfile, day: date) -> list[date]:
    """Tage der Woche von `day` ab heute und ab Programmstart; leer fuer vergangene Wochen."""
    monday = week_start(day)
    first = max(monday, date.today(), profile.program_start_date)
    return [first + timedelta(days=i) for i in range((monday + timedelta(days=6) - first).days + 1)]


def manual_deloads(days: list[date]) -> list[PlanAdjustment]:
    """Von Hand gestartete Erholungswochen (ohne Review-Befund), die einen der Tage abdecken."""
    manual = PlanAdjustment.query.filter_by(kind=KIND_DELOAD, finding_key=None).all()
    return [a for a in manual if any(a.to_span().covers(d) for d in days)]


def deload_state(profile: UserProfile, day: date, spans: list[AdjustmentSpan]) -> dict[str, bool]:
    """Ob fuer die Woche von `day` eine Erholungswoche gestartet bzw. beendet werden kann."""
    days = remaining_days(profile, day)
    blocked = any(
        is_deload_week(phase.phase_id, week) or is_forced_deload(d, spans)
        for d in days
        for phase, week in [phase_week(profile.program_start_date, d)]
    )
    return {"can_start": bool(days) and not blocked, "can_stop": bool(manual_deloads(days))}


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
        session = resolve_cycling(row, phase.phase_id, week, spans, events, profile.indoor_months)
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


def push_best_effort(profile: UserProfile) -> None:
    """Push nach einer Kalender-Aenderung; ein API-Fehler darf die Aenderung nicht scheitern lassen."""
    try:
        push_planned_workouts(profile)
    except IcuError:
        pass  # in push_workouts geloggt und als last_push_error gespeichert
