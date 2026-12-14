from datetime import date, timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from backend.extensions import db
from backend.models.plan_adjustments import PlanAdjustment
from backend.models.training_days import TrainingDay

THIS_MONDAY = date.today() - timedelta(days=date.today().weekday())
PROGRAM_START = THIS_MONDAY - timedelta(weeks=2)  # diese Woche = Base Woche 1
NEXT_MONDAY = THIS_MONDAY + timedelta(weeks=1)


def _day(offset: int) -> str:
    """Tag der naechsten Woche (0 = Montag), liegt immer in der Zukunft."""
    return (NEXT_MONDAY + timedelta(days=offset)).isoformat()


@pytest.fixture()
def profile(client):
    client.post("/api/profile", json={"age": 49, "height_cm": 173, "program_start_date": PROGRAM_START.isoformat(), "rest_weekday": 4})
    client.post("/api/checkins", json={"weight_kg": 74, "bodyfat_pct": 23, "muscle_kg": 30})
    return client


def _slots(week):
    return [(d["cycling"]["slot"] if d["cycling"] else None, d["strength"]["session_id"] if d["strength"] else None) for d in week["days"]]


def test_week_requires_profile(client):
    assert client.get(f"/api/calendar/week/{_day(0)}").status_code == 404


def test_week_is_generated_lazily_and_idempotent(profile, app):
    first = profile.get(f"/api/calendar/week/{_day(3)}").get_json()
    second = profile.get(f"/api/calendar/week/{_day(0)}").get_json()
    assert first == second
    assert first["week_start"] == _day(0)
    assert _slots(first) == [
        ("rekom", "A"), ("schluessel_1", None), ("z2_grundlage", None), ("z2_oder_rekom", "B"),
        (None, None), ("schluessel_2", None), ("lang", None),
    ]
    assert TrainingDay.query.count() == 7


def test_week_rejects_invalid_date(profile):
    assert profile.get("/api/calendar/week/2026-13-01").status_code == 400


def test_day_contains_watts_strength_mobility_and_options(profile):
    profile.post("/api/checkins/ftp-tests", json={"best_1min_power_watts": 300})  # FTP 225
    tuesday = profile.get(f"/api/calendar/day/{_day(1)}").get_json()
    assert tuesday["phase"] == {"phase_id": "base", "week_in_phase": 2, "deload": False}
    interval = next(s for s in tuesday["cycling"]["segments"] if s["label"].startswith("Sweet Spot"))
    assert interval["watts_low"] == 198
    assert tuesday["mobility"]
    assert {o["slot"] for o in tuesday["slot_options"]} >= {"schluessel_1", "lang"}
    monday = profile.get(f"/api/calendar/day/{_day(0)}").get_json()
    assert monday["strength"]["session_id"] == "A"
    assert monday["strength"]["phase"]["number"] == 1


def test_day_without_ftp_has_percent_only(profile):
    tuesday = profile.get(f"/api/calendar/day/{_day(1)}").get_json()
    assert tuesday["cycling"]["message"]
    assert all(s["watts_low"] is None for s in tuesday["cycling"]["segments"])


def test_swap_moves_plan_between_days(profile):
    response = profile.post("/api/calendar/swap", json={"date_a": _day(2), "date_b": _day(3)})
    assert response.status_code == 200
    slots = _slots(response.get_json())
    assert slots[2] == ("z2_oder_rekom", "B")
    assert slots[3] == ("z2_grundlage", None)


def test_swap_creating_consecutive_key_sessions_is_rejected(profile):
    response = profile.post("/api/calendar/swap", json={"date_a": _day(2), "date_b": _day(5)})
    assert response.status_code == 409
    assert response.get_json()["violations"]
    assert _slots(profile.get(f"/api/calendar/week/{_day(0)}").get_json())[2] == ("z2_grundlage", None)


def test_swap_across_weeks_or_in_the_past_is_rejected(profile):
    assert profile.post("/api/calendar/swap", json={"date_a": _day(6), "date_b": _day(7)}).status_code == 400
    last_week = THIS_MONDAY - timedelta(weeks=1)
    past = {"date_a": last_week.isoformat(), "date_b": (last_week + timedelta(days=1)).isoformat()}
    assert profile.post("/api/calendar/swap", json=past).status_code == 400


def test_swap_of_completed_day_is_rejected(profile, app):
    profile.get(f"/api/calendar/week/{_day(0)}")
    row = TrainingDay.query.filter_by(day_date=date.fromisoformat(_day(2))).one()
    row.status = "done"
    db.session.commit()
    assert profile.post("/api/calendar/swap", json={"date_a": _day(2), "date_b": _day(3)}).status_code == 409


def test_future_day_can_be_cancelled_with_reason_and_reverted(profile):
    response = profile.patch(f"/api/calendar/day/{_day(2)}", json={"status": "skipped", "note": "privat"})
    assert response.status_code == 200
    assert (response.get_json()["status"], response.get_json()["note"]) == ("skipped", "privat")
    reverted = profile.patch(f"/api/calendar/day/{_day(2)}", json={"status": "planned"}).get_json()
    assert (reverted["status"], reverted["note"]) == ("planned", None)


def test_future_day_cannot_be_marked_done(profile):
    assert profile.patch(f"/api/calendar/day/{_day(2)}", json={"status": "done"}).status_code == 400


def test_modified_requires_actual_minutes_and_valid_intensity(profile):
    today = date.today().isoformat()
    assert profile.patch(f"/api/calendar/day/{today}", json={"status": "modified"}).status_code == 400
    bad = {"status": "modified", "actual_minutes": 60, "actual_intensity": "nonsense"}
    assert profile.patch(f"/api/calendar/day/{today}", json=bad).status_code == 400
    ok = {"status": "modified", "actual_minutes": 60, "actual_intensity": "moderat_base", "actual_strength_done": False}
    body = profile.patch(f"/api/calendar/day/{today}", json=ok).get_json()
    assert body["actual"] == {"minutes": 60, "intensity": "moderat_base", "strength_done": False}


def test_invalid_status_is_rejected(profile):
    assert profile.patch(f"/api/calendar/day/{_day(2)}", json={"status": "nonsense"}).status_code == 400


def test_cancelled_key_session_offers_reschedule_days(profile):
    body = profile.patch(f"/api/calendar/day/{_day(1)}", json={"status": "skipped"}).get_json()
    assert _day(2) in body["reschedule_options"]
    assert _day(4) not in body["reschedule_options"]  # Fr direkt vor dem Sa-Schluessel
    moved = profile.post("/api/calendar/swap", json={"date_a": _day(1), "date_b": _day(2)})
    assert moved.status_code == 200
    days = moved.get_json()["days"]
    assert (days[1]["status"], days[2]["cycling"]["slot"]) == ("skipped", "schluessel_1")


def test_plan_can_switch_unit_and_adjust_endurance_duration(profile):
    response = profile.put(f"/api/calendar/day/{_day(2)}/plan", json={"cycling_slot": "lang", "planned_minutes": 90})
    assert response.status_code == 200
    cycling = response.get_json()["cycling"]
    assert (cycling["slot"], cycling["minutes"], cycling["adjusted"]) == ("lang", 90, True)


def test_plan_rejects_duration_for_key_session(profile):
    response = profile.put(f"/api/calendar/day/{_day(1)}/plan", json={"planned_minutes": 30})
    assert response.status_code == 400


def test_plan_rejects_unknown_unit(profile):
    assert profile.put(f"/api/calendar/day/{_day(1)}/plan", json={"cycling_slot": "nonsense"}).status_code == 400


def test_plan_rejects_rule_violations(profile):
    consecutive = profile.put(f"/api/calendar/day/{_day(2)}/plan", json={"cycling_slot": "schluessel_1"})
    assert consecutive.status_code == 409
    no_rest_day = profile.put(f"/api/calendar/day/{_day(4)}/plan", json={"strength_session": "A"})
    assert no_rest_day.status_code == 409


def test_plan_can_drop_strength_and_ride(profile):
    body = profile.put(f"/api/calendar/day/{_day(0)}/plan", json={"cycling_slot": None, "strength_session": None}).get_json()
    assert (body["cycling"], body["strength"]) == (None, None)


def test_plan_of_cancelled_day_is_rejected(profile):
    profile.patch(f"/api/calendar/day/{_day(2)}", json={"status": "skipped"})
    assert profile.put(f"/api/calendar/day/{_day(2)}/plan", json={"cycling_slot": "lang"}).status_code == 409


def test_reset_restores_standard_week(profile):
    profile.put(f"/api/calendar/day/{_day(2)}/plan", json={"cycling_slot": "lang", "planned_minutes": 90})
    profile.patch(f"/api/calendar/day/{_day(3)}", json={"status": "skipped", "note": "privat"})
    week = profile.post(f"/api/calendar/week/{_day(0)}/reset").get_json()
    assert _slots(week)[2] == ("z2_grundlage", None)
    assert week["days"][2]["cycling"]["minutes"] == 60
    assert (week["days"][3]["status"], week["days"][3]["note"]) == ("planned", None)


def test_days_before_program_start_are_empty(profile):
    before = (PROGRAM_START - timedelta(days=1)).isoformat()
    body = profile.get(f"/api/calendar/day/{before}").get_json()
    assert (body["started"], body["cycling"], body["strength"], body["slot_options"]) == (False, None, None, [])


def test_day_applies_strength_focus_from_profile(profile):
    profile.put("/api/profile", json={"strength_focus": "core"})
    monday = profile.get(f"/api/calendar/day/{_day(0)}").get_json()
    assert monday["strength"]["focus"] == "core"
    assert any(e["name"] == "Plank (Unterarmstütz)" for e in monday["strength"]["exercises"])
    assert any(e["name"] == "McGill Curl-Up" for e in monday["mobility"])  # Core taeglich


def _month_days(body):
    return [d for week in body["weeks"] for d in week["days"]]


def test_month_returns_full_weeks_and_writes_nothing(profile, app):
    month = (NEXT_MONDAY + timedelta(weeks=8)).strftime("%Y-%m")
    days = _month_days(profile.get(f"/api/calendar/month/{month}").get_json())
    assert len(days) % 7 == 0
    assert date.fromisoformat(days[0]["date"]).weekday() == 0
    assert date.fromisoformat(days[-1]["date"]).weekday() == 6
    first = date.fromisoformat(f"{month}-01")
    in_month = {d["date"] for d in days if d["date"].startswith(month)}
    days_in_month = ((first + timedelta(days=31)).replace(day=1) - first).days
    assert len(in_month) == days_in_month
    assert TrainingDay.query.count() == 0


def test_month_shows_persisted_status(profile):
    profile.patch(f"/api/calendar/day/{_day(1)}", json={"status": "skipped"})
    month = NEXT_MONDAY.strftime("%Y-%m")
    by_date = {d["date"]: d for d in _month_days(profile.get(f"/api/calendar/month/{month}").get_json())}
    assert by_date[_day(1)]["status"] == "skipped"
    assert by_date[_day(2)]["status"] == "planned"


def test_month_requires_profile_and_valid_month(client, profile):
    assert profile.get("/api/calendar/month/2026-13").status_code == 400
    assert profile.get("/api/calendar/month/abc").status_code == 400


def test_month_without_profile_is_404(client):
    assert client.get("/api/calendar/month/2026-10").status_code == 404


def test_week_survives_parallel_creation_of_the_same_days(profile, app, monkeypatch):
    real_commit = db.session.commit
    calls = []

    def racing_commit():
        calls.append(1)
        if len(calls) == 1:  # ein zweiter Request legt dieselbe Woche zuerst an
            db.session.rollback()
            for offset in range(7):
                db.session.add(TrainingDay(day_date=NEXT_MONDAY + timedelta(days=offset)))
            real_commit()
            raise IntegrityError("INSERT", {}, Exception("UNIQUE constraint failed: training_days.day_date"))
        real_commit()

    monkeypatch.setattr(db.session, "commit", racing_commit)
    assert profile.get(f"/api/calendar/week/{_day(0)}").status_code == 200
    assert TrainingDay.query.count() == 7


def test_mobility_routine_drops_on_days_with_ride_and_strength(profile):
    double_day = profile.get(f"/api/calendar/day/{_day(0)}").get_json()  # Rekom + Krafteinheit A
    assert double_day["cycling"] and double_day["strength"]
    assert double_day["mobility"] == []
    ride_only = profile.get(f"/api/calendar/day/{_day(1)}").get_json()
    assert ride_only["strength"] is None and len(ride_only["mobility"]) > 0


def test_week_reports_next_ftp_test_and_benchmark_due(profile, app):
    ftp_day = date.today() + timedelta(days=10)
    db.session.add(TrainingDay(day_date=ftp_day, cycling_slot="ftp_test"))
    db.session.commit()
    tests = profile.get(f"/api/calendar/week/{_day(0)}").get_json()["next_tests"]
    assert tests["ftp"]["date"] == ftp_day.isoformat()
    assert tests["benchmark"]["due"] == date.today().isoformat()  # noch nie getestet: sofort faellig
    assert tests["benchmark"]["date"] is not None
    assert tests["benchmark"]["last_test"] is None


# --- Erholungswoche von Hand ---------------------------------------------


def _week_minutes(week) -> list[float | None]:
    return [d["cycling"]["minutes"] if d["cycling"] else None for d in week["days"]]


def _add_deload(start: date, end: date, finding_key: str | None = None) -> None:
    db.session.add(PlanAdjustment(kind="deload", start_date=start, end_date=end, label="Test", finding_key=finding_key))
    db.session.commit()


def test_deload_shortens_selected_week_only(profile):
    following = (NEXT_MONDAY + timedelta(weeks=1)).isoformat()
    before = profile.get(f"/api/calendar/week/{_day(0)}").get_json()
    following_before = _week_minutes(profile.get(f"/api/calendar/week/{following}").get_json())
    assert before["deload"] == {"can_start": True, "can_stop": False}

    response = profile.post(f"/api/calendar/week/{_day(3)}/deload")

    assert response.status_code == 200
    week = response.get_json()
    assert week["deload"] == {"can_start": False, "can_stop": True}
    assert all(d["phase"]["deload"] for d in week["days"])
    pairs = [(a, b) for a, b in zip(_week_minutes(before), _week_minutes(week)) if a is not None]
    assert pairs and all(after < planned for planned, after in pairs)
    assert _week_minutes(profile.get(f"/api/calendar/week/{following}").get_json()) == following_before


def test_deload_of_running_week_starts_today(profile):
    response = profile.post(f"/api/calendar/week/{THIS_MONDAY.isoformat()}/deload")

    assert response.status_code == 200
    flags = [d["phase"]["deload"] for d in response.get_json()["days"]]
    assert flags == [THIS_MONDAY + timedelta(days=i) >= date.today() for i in range(7)]
    adjustment = PlanAdjustment.query.one()
    assert (adjustment.start_date, adjustment.end_date) == (date.today(), THIS_MONDAY + timedelta(days=6))
    assert adjustment.finding_key is None


def test_deload_of_past_week_is_rejected(profile):
    last_week = (THIS_MONDAY - timedelta(weeks=1)).isoformat()
    assert profile.get(f"/api/calendar/week/{last_week}").get_json()["deload"] == {"can_start": False, "can_stop": False}
    assert profile.post(f"/api/calendar/week/{last_week}/deload").status_code == 400
    assert PlanAdjustment.query.count() == 0


def test_deload_cannot_be_started_twice(profile):
    profile.post(f"/api/calendar/week/{_day(0)}/deload")
    assert profile.post(f"/api/calendar/week/{_day(0)}/deload").status_code == 409
    assert PlanAdjustment.query.count() == 1


def test_deload_is_rejected_in_scheduled_recovery_week(client):
    start = NEXT_MONDAY - timedelta(weeks=12)  # naechste Woche = Build 1 Woche 3 (planmaessige Erholung)
    client.post("/api/profile", json={"age": 49, "height_cm": 173, "program_start_date": start.isoformat(), "rest_weekday": 4})
    assert client.get(f"/api/calendar/week/{_day(0)}").get_json()["deload"] == {"can_start": False, "can_stop": False}
    assert client.post(f"/api/calendar/week/{_day(0)}/deload").status_code == 409


def test_stopping_deload_restores_plan(profile):
    before = _week_minutes(profile.get(f"/api/calendar/week/{_day(0)}").get_json())
    profile.post(f"/api/calendar/week/{_day(0)}/deload")

    response = profile.delete(f"/api/calendar/week/{_day(0)}/deload")

    assert response.status_code == 200
    assert _week_minutes(response.get_json()) == before
    assert PlanAdjustment.query.count() == 0


def test_stopping_deload_midweek_keeps_past_days(profile):
    start = date.today() - timedelta(days=2)
    _add_deload(start, THIS_MONDAY + timedelta(days=6))

    assert profile.delete(f"/api/calendar/week/{THIS_MONDAY.isoformat()}/deload").status_code == 200

    adjustment = PlanAdjustment.query.one()
    assert (adjustment.start_date, adjustment.end_date) == (start, date.today() - timedelta(days=1))


def test_stopping_leaves_deload_from_review_untouched(profile):
    _add_deload(NEXT_MONDAY, NEXT_MONDAY + timedelta(days=6), finding_key="recovery_warning:x")

    assert profile.get(f"/api/calendar/week/{_day(0)}").get_json()["deload"] == {"can_start": False, "can_stop": False}
    assert profile.delete(f"/api/calendar/week/{_day(0)}/deload").status_code == 404
    assert PlanAdjustment.query.count() == 1


def _long_ride_minutes(client, months):
    client.put("/api/profile", json={"indoor_months": months})
    return client.get(f"/api/calendar/day/{_day(6)}").get_json()["cycling"]


def test_long_ride_is_shortened_only_in_indoor_months(profile):
    month = date.fromisoformat(_day(6)).month
    outdoor = _long_ride_minutes(profile, [])
    indoor = _long_ride_minutes(profile, [month])
    assert outdoor["minutes"] >= 120 and not outdoor["indoor"]
    assert indoor["minutes"] == 5 * round(outdoor["minutes"] * 0.75 / 5)
    assert (indoor["indoor"], indoor["outdoor_minutes"]) == (True, outdoor["minutes"])
    assert _long_ride_minutes(profile, [m for m in range(1, 13) if m != month])["minutes"] == outdoor["minutes"]


def test_manual_duration_wins_over_indoor_shortening(profile):
    month = date.fromisoformat(_day(6)).month
    profile.put("/api/profile", json={"indoor_months": [month]})
    cycling = profile.put(f"/api/calendar/day/{_day(6)}/plan", json={"planned_minutes": 150}).get_json()["cycling"]
    assert (cycling["minutes"], cycling["adjusted"], cycling["indoor"]) == (150, True, False)


def _long_option_and_ride(client):
    day = client.get(f"/api/calendar/day/{_day(6)}").get_json()
    return next(o for o in day["slot_options"] if o["slot"] == "lang"), day["cycling"]


def test_slot_option_shows_indoor_duration_as_default(profile):
    """Das Formular verwirft die Standarddauer als Override; sie muss darum der angezeigten Dauer entsprechen."""
    profile.put("/api/profile", json={"indoor_months": [date.fromisoformat(_day(6)).month]})
    option, cycling = _long_option_and_ride(profile)
    assert cycling["indoor"]
    assert (option["title"], option["minutes"]) == (cycling["title"], cycling["minutes"])

    outdoor = cycling["outdoor_minutes"]
    profile.put(f"/api/calendar/day/{_day(6)}/plan", json={"planned_minutes": outdoor})
    changed_option, changed = _long_option_and_ride(profile)
    assert (changed["minutes"], changed["adjusted"]) == (outdoor, True)
    assert changed_option["minutes"] == option["minutes"]  # Standard bleibt, der Override zaehlt nicht mit


def test_slot_option_shows_recovery_week_duration_as_default(profile):
    profile.put("/api/profile", json={"indoor_months": []})
    _add_deload(NEXT_MONDAY, NEXT_MONDAY + timedelta(days=6))
    option, cycling = _long_option_and_ride(profile)
    assert option["minutes"] == cycling["minutes"]
