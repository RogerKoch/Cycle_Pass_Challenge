from datetime import date, timedelta

import pytest

from backend.engine import velo_metrics as metrics
from backend.engine.imported_training import ActivityRecord
from backend.extensions import db
from backend.integrations.intervals_icu import IcuError, parse_activity, parse_power_curves
from backend.models.checkins import Checkin
from backend.models.intervals import IcuActivity
from backend.models.user_profile import UserProfile

TODAY = date.today()


@pytest.fixture()
def profile(app):
    row = UserProfile(age=49, height_cm=173, program_start_date=TODAY - timedelta(days=30))
    db.session.add(row)
    db.session.commit()
    return row


def test_parser_reads_elevation_and_zone_times_without_sweet_spot():
    record = parse_activity({
        "id": "a", "start_date_local": "2026-10-01T08:00:00", "type": "Ride", "total_elevation_gain": 812.4,
        "icu_zone_times": [{"id": "Z2", "secs": 600}, {"id": "SS", "secs": 500}, {"id": "Z1", "secs": 60}],
        "icu_hr_zone_times": [10, 20, 30],
    })
    assert record.elevation_gain == 812.4
    assert record.zone_secs == [60, 600, 0, 0, 0, 0, 0]
    assert record.hr_zone_secs == [10, 20, 30, 0, 0, 0, 0]


def test_zones_above_seven_count_into_the_last_one():
    record = parse_activity({"id": "a", "start_date_local": "2026-10-01T08:00:00",
                             "icu_zone_times": [{"id": "Z7", "secs": 5}, {"id": "Z8", "secs": 7}]})
    assert record.zone_secs == [0, 0, 0, 0, 0, 0, 12]


@pytest.mark.parametrize("value", [None, [], "x", [{"id": "SS", "secs": 5}]])
def test_parser_ignores_missing_or_unknown_zone_times(value):
    record = parse_activity({"id": "a", "start_date_local": "2026-10-01T08:00:00", "icu_zone_times": value})
    assert record.zone_secs is None


def test_elevation_counts_outdoor_rides_only():
    rides = [
        ActivityRecord("a", TODAY, "Ride", elevation_gain=500),
        ActivityRecord("b", TODAY, "VirtualRide", elevation_gain=900),
        ActivityRecord("c", TODAY, "Ride", trainer=True, elevation_gain=900),
    ]
    assert metrics.outdoor_elevation(rides) == 500


def test_overview_sums_elevation_and_zone_hours_per_week(client, profile):
    db.session.add(IcuActivity(
        icu_id="a", day=TODAY, type="Ride", elevation_gain=1200,
        zone_secs=[0, 3600, 0, 0, 0, 0, 0], hr_zone_secs=None,
    ))
    db.session.commit()
    data = client.get("/api/velo/overview").get_json()
    assert data["elevation"]["points"][-1]["meters"] == 1200
    week = data["zones"]["points"][-1]
    assert week["power"] == [0, 1, 0, 0, 0, 0, 0] and week["hr"] == [0] * 7


def test_parse_power_curves_picks_the_dashboard_durations():
    body = {"list": [{"id": "r.2026-10-01.2026-10-31", "secs": [1, 5, 60, 90], "values": [900, 700, 350, 300]}]}
    assert parse_power_curves(body) == {"r.2026-10-01.2026-10-31": {5: 700, 60: 350}}


class CurveClient:
    def __init__(self, error=None):
        self.error = error
        self.asked = None

    def fetch_power_curves(self, curves):
        self.asked = curves
        if self.error:
            raise IcuError(self.error)
        return {curves[0]: {5: 700, 60: 350}, curves[1]: {5: 650}}


def test_power_curve_compares_with_the_same_length_before(app, client):
    fake = CurveClient()
    app.config["INTERVALS_ICU_CLIENT"] = fake
    data = client.get("/api/velo/power-curve?from=2026-10-11&to=2026-10-20").get_json()
    assert fake.asked == ["r.2026-10-11.2026-10-20", "r.2026-10-01.2026-10-10"]
    assert data["points"] == [{"secs": 5, "now": 700, "before": 650}, {"secs": 60, "now": 350, "before": None}]
    assert data["reason"] is None


def test_power_curve_carries_the_last_weight_of_each_period(app, client):
    app.config["INTERVALS_ICU_CLIENT"] = CurveClient()
    url = "/api/velo/power-curve?from=2026-10-11&to=2026-10-20"
    assert client.get(url).get_json()["weight"] == {"now": None, "before": None}
    db.session.add_all([
        Checkin(checkin_date=date(2026, 10, day), weight_kg=kg, bodyfat_pct=20, muscle_kg=35)
        for day, kg in ((12, 73), (20, 72), (21, 60))
    ])
    db.session.commit()
    assert client.get(url).get_json()["weight"] == {"now": 72, "before": None}
    db.session.add(Checkin(checkin_date=date(2026, 9, 1), weight_kg=74, bodyfat_pct=20, muscle_kg=35))
    db.session.commit()
    assert client.get(url).get_json()["weight"] == {"now": 72, "before": 74}


def test_power_curve_explains_api_errors(app, client):
    app.config["INTERVALS_ICU_CLIENT"] = CurveClient(error="intervals.icu antwortet mit HTTP 500")
    data = client.get("/api/velo/power-curve?from=2026-10-11&to=2026-10-20").get_json()
    assert data["points"] == [] and "500" in data["reason"]


def test_power_curve_without_key_explains_itself(app, client):
    app.config["INTERVALS_ICU_API_KEY"] = None
    data = client.get("/api/velo/power-curve?from=2026-10-11&to=2026-10-20").get_json()
    assert data["points"] == [] and data["reason"]


@pytest.mark.parametrize("query", ["", "from=x&to=2026-10-20", "from=2026-10-20&to=2026-10-11",
                                   "from=2020-01-01&to=2026-10-20", "from=0001-01-01&to=0001-12-01",
                                   "from=9999-12-31&to=2026-01-01"])
def test_power_curve_rejects_invalid_periods(client, query):
    assert client.get(f"/api/velo/power-curve?{query}").status_code == 400
