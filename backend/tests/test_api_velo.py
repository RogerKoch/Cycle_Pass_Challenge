from datetime import date, timedelta

import pytest

from backend.extensions import db
from backend.models.checkins import Checkin
from backend.models.ftp_tests import FtpTest
from backend.models.intervals import IcuActivity, IcuWellness
from backend.models.training_days import TrainingDay
from backend.models.user_profile import UserProfile

TODAY = date.today()
START = TODAY - timedelta(days=30)


@pytest.fixture()
def profile(app):
    row = UserProfile(age=49, height_cm=173, program_start_date=START)
    db.session.add(row)
    db.session.commit()
    return row


def add_ride(day, icu_id="i1", **kwargs):
    values = {"type": "Ride", "moving_seconds": 2 * 3600, "training_load": 80, **kwargs}
    db.session.add(IcuActivity(icu_id=icu_id, day=day, **values))
    db.session.commit()


def get_overview(client):
    response = client.get("/api/velo/overview")
    assert response.status_code == 200
    return response.get_json()


def month_day(client, day):
    response = client.get(f"/api/velo/month/{day:%Y-%m}")
    assert response.status_code == 200
    return next(d for d in response.get_json()["days"] if d["date"] == day.isoformat())


def test_without_profile_both_endpoints_answer_404(client):
    assert client.get("/api/velo/overview").status_code == 404
    assert client.get("/api/velo/month/2026-10").status_code == 404


@pytest.mark.parametrize("url", ["/api/velo/month/2026-13", "/api/velo/month/abc"])
def test_invalid_parameters_are_rejected(client, profile, url):
    assert client.get(url).status_code == 400


def test_empty_database_gives_a_reason_for_every_element(client, profile):
    data = get_overview(client)
    assert data["tiles"]["values"] is None and data["tiles"]["reason"]
    for name in ("fitness", "power", "decoupling", "ftp"):
        assert data[name]["points"] == [] and data[name]["reason"], name
    assert data["intervals"]["history_loaded_at"] is None


def test_weeks_without_rides_or_target_give_a_reason(client, profile):
    profile.program_start_date = TODAY + timedelta(days=10)
    db.session.commit()
    weeks = get_overview(client)["weeks"]
    assert weeks["points"] == [] and weeks["reason"]


def test_program_in_the_future_has_weeks_without_target(client, profile):
    add_ride(TODAY, history=True)
    profile.program_start_date = TODAY + timedelta(days=10)
    db.session.commit()
    data = get_overview(client)
    assert data["program_start"] == profile.program_start_date.isoformat()
    assert all(w["target_hours"] is None for w in data["weeks"]["points"])


def test_fitness_points_carry_fatigue(client, profile):
    db.session.add(IcuWellness(day=TODAY, ctl=36, atl=50))
    db.session.commit()
    assert get_overview(client)["fitness"]["points"] == [
        {"date": TODAY.isoformat(), "fitness": 36, "fatigue": 50, "form": -14}
    ]


def test_tiles_show_latest_fitness_with_change_over_four_weeks(client, profile):
    db.session.add_all([
        IcuWellness(day=TODAY - timedelta(days=28), ctl=30, atl=30),
        IcuWellness(day=TODAY, ctl=36, atl=50),
    ])
    db.session.commit()
    values = get_overview(client)["tiles"]["values"]
    assert (values["fitness"], values["fatigue"], values["form"], values["fitness_delta"]) == (36, 50, -14, 6)
    assert values["form_warning"] is False


def test_history_rides_count_and_hidden_rides_do_not(client, profile):
    add_ride(TODAY, "h", history=True, power_hr_z2=1.2, power_hr_z2_mins=30, decoupling=4.0, intensity=65)
    add_ride(TODAY, "x", ignored=True, power_hr_z2=2.0, power_hr_z2_mins=30)
    data = get_overview(client)
    assert data["power"]["points"] == [{"date": TODAY.isoformat(), "indoor": None, "outdoor": pytest.approx(162)}]
    assert data["decoupling"]["points"] == [{"date": TODAY.isoformat(), "indoor": None, "outdoor": 4.0}]
    assert data["weeks"]["points"][-1]["hours"] == 2
    day = month_day(client, TODAY)
    assert (day["state"], day["load"]) == ("outdoor", 80)
    assert [(r["minutes"], r["decoupling"], r["indoor"]) for r in day["rides"]] == [(120, 4.0, False)]


def test_indoor_and_outdoor_rides_of_a_day_stay_apart(client, profile):
    values = {"power_hr_z2_mins": 30, "intensity": 65}
    add_ride(TODAY, "a", type="VirtualRide", power_hr_z2=1.0, decoupling=6.0, **values)
    add_ride(TODAY, "b", trainer=True, power_hr_z2=1.2, decoupling=8.0, **values)
    add_ride(TODAY, "c", power_hr_z2=1.4, decoupling=3.0, **values)
    data = get_overview(client)
    assert data["power"]["points"] == [
        {"date": TODAY.isoformat(), "indoor": pytest.approx(148.5), "outdoor": pytest.approx(189)}
    ]
    assert data["decoupling"]["points"] == [{"date": TODAY.isoformat(), "indoor": 7.0, "outdoor": 3.0}]


@pytest.mark.parametrize(("kwargs", "drift"), [
    ({"moving_seconds": 90 * 60, "intensity": 75}, 4.2),
    ({"moving_seconds": 89 * 60, "intensity": 75}, None),
    ({"moving_seconds": 90 * 60, "intensity": 76}, None),
])
def test_heart_rate_drift_is_the_same_on_all_three_pages(client, profile, kwargs, drift):
    add_ride(TODAY, decoupling=4.2, **kwargs)
    points = get_overview(client)["decoupling"]["points"]
    assert [p["outdoor"] for p in points] == ([] if drift is None else [drift])
    assert month_day(client, TODAY)["rides"][0]["decoupling"] == drift
    assert client.get("/api/velo/ride/i1").get_json()["ride"]["decoupling"] == drift


def test_overview_reaches_before_program_start_without_target(client, profile):
    add_ride(START - timedelta(days=60), history=True, power_hr_z2=1.0, power_hr_z2_mins=30)
    data = get_overview(client)
    assert len(data["power"]["points"]) == 1
    assert data["weeks"]["points"][0]["target_hours"] is None
    assert data["weeks"]["points"][-1]["target_hours"] > 0


def test_feedback_without_import_counts_as_done(client, profile):
    db.session.add(TrainingDay(day_date=TODAY, cycling_slot="lang", status="done", actual_minutes=90))
    db.session.commit()
    assert get_overview(client)["weeks"]["points"][-1]["hours"] == 1.5
    assert month_day(client, TODAY)["state"] == "done"


def test_day_carries_the_planned_session(client, profile):
    tomorrow = TODAY + timedelta(days=1)
    db.session.add(TrainingDay(day_date=tomorrow, cycling_slot="lang", status="planned"))
    db.session.commit()
    day = month_day(client, tomorrow)
    assert day["rides"] == []
    assert day["plan"]["title"] and day["plan"]["minutes"] > 0


def test_days_before_program_start_are_empty(client, profile):
    assert month_day(client, START - timedelta(days=1))["state"] is None


def test_ftp_per_kg_uses_the_weight_before_the_test(client, profile):
    db.session.add_all([
        Checkin(checkin_date=TODAY - timedelta(days=10), weight_kg=75, bodyfat_pct=20, muscle_kg=35),
        Checkin(checkin_date=TODAY, weight_kg=60, bodyfat_pct=20, muscle_kg=35),
        FtpTest(test_date=TODAY - timedelta(days=5), best_1min_power_watts=300, ftp_watts=225),
    ])
    db.session.commit()
    assert [p["value"] for p in get_overview(client)["ftp"]["points"]] == [3.0]


def test_looking_does_not_create_training_days(client, profile):
    get_overview(client)
    client.get(f"/api/velo/month/{TODAY + timedelta(days=90):%Y-%m}")
    assert TrainingDay.query.count() == 0
