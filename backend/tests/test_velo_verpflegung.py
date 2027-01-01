"""Verpflegungsziel vor und nach der Fahrt, Verlauf und Karte (docs/specs/2026-12-31-velo-verpflegung.md)."""

from datetime import date, timedelta

import pytest

from backend.engine.nutrition_calc import CyclingIntensity
from backend.extensions import db
from backend.models.checkins import Checkin
from backend.models.events import Event
from backend.models.food import FoodLogEntry
from backend.models.intervals import IcuActivity
from backend.models.training_days import TrainingDay
from backend.models.user_profile import UserProfile
from backend.services.day_plan import build_plan

TODAY = date.today()
DAY = timedelta(days=1)
RIDE_DAY = TODAY - 10 * DAY


@pytest.fixture()
def profile(app):
    row = UserProfile(
        age=49, height_cm=173, program_start_date=TODAY - 30 * DAY,
        base_kcal=2050, base_protein_g=107, base_carbs_g=198, base_fat_g=83,
    )
    add(row, Checkin(checkin_date=TODAY - 30 * DAY, weight_kg=74, bodyfat_pct=20, muscle_kg=30))
    return row


def add(*rows):
    db.session.add_all(rows)
    db.session.commit()


def plan_day(day=RIDE_DAY, slot="z2_grundlage", **kwargs):
    row = TrainingDay.query.filter_by(day_date=day).first() or TrainingDay(day_date=day)
    row.cycling_slot = slot
    for key, value in {"status": "planned", "strength_session": None, **kwargs}.items():
        setattr(row, key, value)
    add(row)


def ride(seconds, day=RIDE_DAY, icu_id="a", **kwargs):
    add(IcuActivity(**{"icu_id": icu_id, "day": day, "type": "VirtualRide", "moving_seconds": seconds,
                       "joules": 600_000, "intensity": 65, **kwargs}))


def eat(carbs, day=RIDE_DAY, meal="intra", status="eaten"):
    add(FoodLogEntry(entry_date=day, meal=meal, status=status, label="Gel", kcal=carbs * 4, protein_g=0, carbs_g=carbs, fat_g=0))


def hourly(day=RIDE_DAY):
    fueling = build_plan(day)["fueling"]
    return fueling["carbs_g_per_hour_min"], fueling["carbs_g_per_hour_max"]


# --- Ziel vor und nach der Fahrt ---

def test_hard_session_keeps_its_target_after_the_import(profile):
    plan_day(slot="schluessel_1")
    assert hourly() == (60, 90)
    ride(71 * 60 + 28, intensity=74.9)
    plan = build_plan(RIDE_DAY)
    assert hourly() == (60, 90)
    assert next(s for s in plan["timeline"] if s["slot"] == "intra")["carbs_g"] == pytest.approx(88.75)
    assert plan["day_type"] == "langer_harter_tag"


def test_easy_plan_ridden_hard_counts_as_hard(profile):
    plan_day()
    ride(70 * 60, intensity=85)
    assert hourly() == (60, 90)


@pytest.mark.parametrize("feedback", [
    {"status": "skipped"}, {"status": "modified", "actual_intensity": CyclingIntensity.MODERAT_BASE.value},
])
def test_feedback_replaces_the_planned_intensity(profile, feedback):
    plan_day(slot="schluessel_1", **feedback)
    ride(70 * 60, intensity=65)
    assert hourly() == (40, 60)


@pytest.mark.parametrize(("seconds", "target"), [
    (60 * 60 + 20, (0, 0)), (61 * 60, (40, 60)), (120 * 60 + 22, (40, 60)), (121 * 60, (60, 90)),
])
def test_target_counts_full_minutes(profile, seconds, target):
    plan_day()
    ride(seconds)
    assert hourly() == target


def test_ramp_test_over_an_hour_by_seconds_needs_only_water(profile):
    plan_day(slot="ftp_test")
    ride(60 * 60 + 20, intensity=85)
    assert hourly() == (0, 0)


def test_burned_kcal_still_come_from_the_measurement(profile):
    plan_day(slot="schluessel_1")
    ride(60 * 60 + 20, joules=612_000, intensity=65)
    assert build_plan(RIDE_DAY)["nutrition"]["cycling_kcal"] == pytest.approx(612)


def test_todays_import_keeps_the_hard_target(profile):
    plan_day(TODAY, slot="schluessel_1")
    ride(70 * 60, TODAY, intensity=70)
    assert hourly(TODAY) == (60, 90)


# --- Verlauf und Karte ---

def series(client):
    response = client.get("/api/velo/overview")
    assert response.status_code == 200
    return response.get_json()["fueling"]


def card(client, icu_id="a"):
    return client.get(f"/api/velo/ride/{icu_id}").get_json()["fueling"]


def test_eaten_carbs_are_shown_per_hour_against_the_target(client, profile):
    plan_day(slot="schluessel_1")
    ride(71 * 60 + 28, intensity=74.9)
    eat(37.0)
    eat(20.6)
    [point] = series(client)["points"]
    assert point["per_hour"] == 49 and point["reached"] is False and point["minutes"] == 71
    assert point["target"] == {"low": 60, "high": 90, "grams_low": 71, "grams_high": 106.5}
    assert card(client) == point


def test_the_rounded_value_decides(client, profile):
    plan_day(slot="schluessel_1")
    ride(60 * 60)
    eat(59.6)
    [point] = series(client)["points"]
    assert point["per_hour"] == 60 and point["reached"] is True


def test_two_rides_of_a_day_are_one_point(client, profile):
    plan_day()
    ride(40 * 60)
    ride(60 * 60, icu_id="b")
    eat(75)
    [point] = series(client)["points"]
    assert (point["rides"], point["minutes"], point["per_hour"]) == (2, 100, 45)
    assert card(client, "a") == card(client, "b") == point


def test_missing_and_only_planned_entries_are_not_zero(client, profile):
    for offset in range(4):
        plan_day(RIDE_DAY + offset * DAY)
        ride(90 * 60, RIDE_DAY + offset * DAY, icu_id=f"r{offset}")
    eat(60)
    eat(60, RIDE_DAY + 2 * DAY, status="planned")
    eat(0, RIDE_DAY + 3 * DAY)
    points = series(client)["points"]
    assert [p["per_hour"] for p in points] == [40, None, None, 0]
    assert [p["reached"] for p in points] == [True, None, None, False]
    assert [p["planned_only"] for p in points] == [False, False, True, False]


def test_series_starts_with_the_first_entry_and_ignores_the_old_meal(client, profile):
    for offset in range(3):
        plan_day(RIDE_DAY + offset * DAY)
        ride(90 * 60, RIDE_DAY + offset * DAY, icu_id=f"r{offset}")
    eat(80, meal="training")
    eat(60, RIDE_DAY + DAY, status="planned")
    assert series(client) == {"points": [], "reason": "Braucht Einträge «Während dem Training» im Essprotokoll."}
    eat(60, RIDE_DAY + 2 * DAY)
    assert [p["date"] for p in series(client)["points"]] == [(RIDE_DAY + 2 * DAY).isoformat()]


def test_days_without_ride_or_without_target_are_left_out(client, profile):
    plan_day(slot=None, strength_session="A", status="done")  # nur Kraft
    eat(30)
    plan_day(RIDE_DAY + DAY)
    ride(50 * 60, RIDE_DAY + DAY)
    assert series(client)["points"] == []
    assert card(client) is None
    eat(20, RIDE_DAY + DAY)
    assert series(client)["points"] == []
    assert card(client)["target"] is None and card(client)["per_hour"] == 24


def test_ramp_test_is_left_out(client, profile):
    eat(40, RIDE_DAY - DAY)
    plan_day(slot="ftp_test")
    ride(60 * 60 + 20, intensity=85)
    assert series(client)["points"] == []


def test_ride_reported_without_recording_counts(client, profile):
    plan_day(status="modified", actual_minutes=90)
    eat(60)
    [point] = series(client)["points"]
    assert (point["rides"], point["minutes"], point["per_hour"]) == (0, 90, 40)


@pytest.mark.parametrize("event_in", [None, 3])
def test_target_is_the_one_of_the_food_page(client, profile, event_in):
    if event_in:
        add(Event(name="Rennen", event_date=RIDE_DAY + event_in * DAY, priority="A", expected_minutes=240))
    plan_day()
    ride(80 * 60)
    eat(50)
    low, high = hourly()
    assert (low, high) == ((30, 60) if event_in else (40, 60))
    [point] = series(client)["points"]
    assert (point["target"]["low"], point["target"]["high"]) == (low, high)
    assert card(client)["target"] == point["target"]


def test_looking_does_not_create_training_days(client, profile):
    ride(90 * 60, TODAY)
    eat(60, TODAY)
    client.get("/api/velo/overview")
    client.get("/api/velo/ride/a")
    assert TrainingDay.query.count() == 0


def test_rides_without_a_plan_have_no_card(client, profile):
    ride(90 * 60, TODAY - 60 * DAY)
    assert card(client) is None


def test_days_with_a_backfilled_ride_are_left_out(client, profile):
    plan_day()
    ride(180 * 60, history=True)
    eat(120)
    assert series(client)["points"] == []
    assert card(client) is None
