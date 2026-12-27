from datetime import date, timedelta

import pytest

from backend.engine import velo_metrics as metrics
from backend.engine.imported_training import ActivityRecord

TODAY = date(2026, 10, 20)


def ride(**kwargs):
    values = {"icu_id": "r", "day": TODAY, "type": "Ride", "moving_seconds": 2 * 3600, **kwargs}
    return ActivityRecord(**values)


@pytest.mark.parametrize(("kwargs", "indoor"), [
    ({}, False), ({"type": "VirtualRide"}, True), ({"trainer": True}, True), ({"trainer": False}, False),
])
def test_indoor_is_virtual_or_trainer(kwargs, indoor):
    assert metrics.is_indoor(ride(**kwargs)) is indoor


def test_form_warns_only_below_minus_30_percent_of_fitness():
    assert metrics.form_warning(40, -12.1)
    assert not metrics.form_warning(40, -12)


def test_power_needs_twenty_minutes_in_zone_2():
    assert metrics.power_at_reference_hr(ride(power_hr_z2=1.2, power_hr_z2_mins=20)) == pytest.approx(1.2 * 135)
    assert metrics.power_at_reference_hr(ride(power_hr_z2=1.2, power_hr_z2_mins=19)) is None
    assert metrics.power_at_reference_hr(ride()) is None


@pytest.mark.parametrize(("kwargs", "expected"), [
    ({"decoupling": 3.0, "intensity": 70}, 3.0),
    ({"decoupling": 3.0}, 3.0),
    ({"decoupling": 3.0, "intensity": 76}, None),
    ({"decoupling": 3.0, "moving_seconds": 5399}, None),
    ({}, None),
])
def test_decoupling_counts_only_long_easy_rides(kwargs, expected):
    assert metrics.long_ride_decoupling(ride(**kwargs)) == expected


@pytest.mark.parametrize(("day", "rides", "status", "planned", "expected"), [
    (-1, [ride(type="VirtualRide")], "planned", True, "indoor"),
    (-1, [ride(type="VirtualRide"), ride()], None, False, "outdoor"),
    (-1, [], "planned", True, "skipped"),
    (-1, [], "done", True, "done"),
    (0, [], "planned", True, "planned"),
    (1, [], "planned", True, "planned"),
    (1, [], "skipped", True, "skipped"),
    (-1, [], "planned", False, None),
    (-1, [], None, True, None),
])
def test_day_state(day, rides, status, planned, expected):
    assert metrics.day_state(TODAY + timedelta(days=day), TODAY, rides, status, planned) == expected


def test_load_sums_rides_and_is_none_without_values():
    assert metrics.ride_load([ride(training_load=40), ride(training_load=25), ride()]) == 65
    assert metrics.ride_load([ride()]) is None
