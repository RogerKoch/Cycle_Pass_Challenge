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
from backend.services import training_calendar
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
