from datetime import date, timedelta

import pytest

from backend.engine.imported_training import ActivityRecord
from backend.extensions import db
from backend.integrations.intervals_icu import (
    IcuError,
    WellnessRecord,
    backfill,
    get_state,
    parse_activity,
    parse_wellness,
    sync,
)
from backend.models.checkins import Checkin
from backend.models.ftp_tests import FtpTest
from backend.models.intake import IntakeDay
from backend.models.intervals import IcuActivity, IcuWellness, imported_records
from backend.models.training_days import TrainingDay

TODAY = date(2026, 10, 20)
OLD = TODAY - timedelta(days=40)


class HistoryClient:
    """Liefert je Abruf nur die Eintraege im angefragten Zeitraum."""

    def __init__(self, activities=(), wellness=(), fail_on_call=None):
        self.activities = list(activities)
        self.wellness = list(wellness)
        self.fail_on_call = fail_on_call
        self.windows = []

    def fetch_activities(self, oldest, newest):
        self.windows.append((oldest, newest))
        if len(self.windows) == self.fail_on_call:
            raise IcuError("intervals.icu antwortet mit HTTP 500")
        return [a for a in self.activities if oldest <= a.day <= newest]

    def fetch_wellness(self, oldest, newest):
        return [w for w in self.wellness if oldest <= w.day <= newest]

    def fetch_sport_settings(self):
        return [{"types": ["Ride"], "ftp": 250}]


def _ride(icu_id="h1", day=OLD, **kwargs):
    return ActivityRecord(icu_id=icu_id, day=day, type="VirtualRide", moving_seconds=3600, joules=700_000, **kwargs)


def _weigh_in(day=OLD):
    return WellnessRecord(day, resting_hr=55, hrv=40, weight_kg=72.0, body_fat_pct=21.0, ctl=30.5, atl=42.0)


def test_parsers_read_the_dashboard_fields():
    activity = parse_activity({
        "id": "i1", "start_date_local": "2026-09-01T07:00:00", "type": "Ride", "trainer": True,
        "decoupling": 3.4, "icu_power_hr_z2": 1.2, "icu_power_hr_z2_mins": 45,
    })
    wellness = parse_wellness({"id": "2026-09-01", "ctl": 30.5, "atl": 42.0})
    assert (activity.trainer, activity.decoupling, activity.power_hr_z2, activity.power_hr_z2_mins) == (True, 3.4, 1.2, 45)
    assert (wellness.ctl, wellness.atl) == (30.5, 42.0)


@pytest.mark.parametrize("marker", [{"_note": "STRAVA activities are not available"}, {"source": "STRAVA"}])
def test_strava_stubs_with_date_are_skipped(marker):
    assert parse_activity({"id": "i1", "start_date_local": "2026-09-01T07:00:00", **marker}) is None


def test_backfill_covers_a_year_up_to_the_sync_window_in_chunks(app):
    client = HistoryClient()
    backfill(client, TODAY)
    assert client.windows[0][0] == TODAY - timedelta(days=365)
    assert client.windows[-1][1] == TODAY - timedelta(days=15)
    assert all((end - start).days < 90 for start, end in client.windows)
    assert all(b[0] == a[1] + timedelta(days=1) for a, b in zip(client.windows, client.windows[1:]))


def test_backfill_leaves_checkins_ftp_training_days_and_past_calendar_alone(app):
    db.session.add(Checkin(checkin_date=OLD - timedelta(days=5), weight_kg=74.0, bodyfat_pct=23.0, muscle_kg=30.0))
    db.session.commit()

    result = backfill(HistoryClient([_ride()], [_weigh_in()]), TODAY)

    assert (result.activities_added, result.wellness_days) == (1, 1)
    assert (Checkin.query.count(), FtpTest.query.count(), TrainingDay.query.count()) == (1, 0, 0)
    assert imported_records(OLD, OLD) == {}
    assert IcuActivity.query.one().history is True
    row = IcuWellness.query.one()
    assert (row.ctl, row.atl) == (30.5, 42.0)
    assert (row.weight_kg, row.body_fat_pct, row.resting_hr, row.hrv) == (None, None, None, None)
    assert get_state("history_loaded_at") is not None


def test_backfill_only_fills_new_fields_of_already_synced_activities(app):
    db.session.add(IcuActivity(icu_id="h1", day=OLD, type="Ride", name="Alt", joules=500_000))
    db.session.add(IcuActivity(icu_id="gone", day=OLD, type="Ride"))
    db.session.commit()

    backfill(HistoryClient([_ride(name="Neu", decoupling=4.0, trainer=True)]), TODAY)

    row = IcuActivity.query.filter_by(icu_id="h1").one()
    assert (row.type, row.name, row.joules, row.history) == ("Ride", "Alt", 500_000, False)
    assert (row.decoupling, row.trainer) == (4.0, True)
    assert IcuActivity.query.filter_by(icu_id="gone").count() == 1


def test_repeated_backfill_updates_own_rows_and_keeps_hidden_ones_hidden(app):
    backfill(HistoryClient([_ride("h1"), _ride("h2")]), TODAY)
    IcuActivity.query.filter_by(icu_id="h1").one().ignored = True
    db.session.commit()

    result = backfill(HistoryClient([_ride("h1", name="Umbenannt")]), TODAY)

    assert (result.activities_added, result.activities_removed) == (0, 1)
    row = IcuActivity.query.one()
    assert (row.icu_id, row.name, row.ignored, row.history) == ("h1", "Umbenannt", True, True)


def test_failed_backfill_writes_nothing(app):
    with pytest.raises(IcuError):
        backfill(HistoryClient([_ride(day=TODAY - timedelta(days=360))], fail_on_call=3), TODAY)
    assert IcuActivity.query.count() == 0
    assert get_state("history_loaded_at") is None


def test_sync_after_backfill_leaves_history_rows_and_checkins_alone(app):
    db.session.add(Checkin(checkin_date=OLD - timedelta(days=5), weight_kg=74.0, bodyfat_pct=23.0, muscle_kg=30.0))
    db.session.commit()
    client = HistoryClient([_ride()], [_weigh_in()])
    backfill(client, TODAY)

    sync(client, TODAY)

    assert Checkin.query.count() == 1
    assert IcuActivity.query.one().history is True
    assert IcuWellness.query.one().ctl == 30.5


def test_history_ride_moved_into_the_sync_window_counts_again(app):
    backfill(HistoryClient([_ride()]), TODAY)

    sync(HistoryClient([_ride(day=TODAY - timedelta(days=2))]), TODAY)

    assert IcuActivity.query.one().history is False
    assert list(imported_records(TODAY - timedelta(days=2), TODAY)) == [TODAY - timedelta(days=2)]


def test_backfill_changes_neither_review_findings_nor_past_day_plan(app, client):
    start = date.today() - timedelta(days=60)
    client.post("/api/profile", json={"age": 49, "height_cm": 173, "program_start_date": start.isoformat()})
    client.post("/api/checkins", json={"weight_kg": 74, "bodyfat_pct": 23, "muscle_kg": 30})
    past = date.today() - timedelta(days=20)
    plan_url = f"/api/plan/{past.isoformat()}"
    before = (client.get("/api/review").get_json(), client.get(plan_url).get_json(), IntakeDay.query.count())
    wellness = [WellnessRecord(date.today() - timedelta(days=d), resting_hr=70, hrv=20, ctl=30, atl=40)
                for d in range(15, 25)]

    assert client.get(plan_url).status_code == 200
    assert client.get("/api/review").status_code == 200

    backfill(HistoryClient([_ride(day=past)], wellness), date.today())

    after = (client.get("/api/review").get_json(), client.get(plan_url).get_json(), IntakeDay.query.count())
    assert after == before


def test_backfill_endpoint_without_key_is_rejected(client):
    assert client.post("/api/intervals/backfill").status_code == 409


def test_backfill_endpoint_reports_counts_and_api_errors(app, client):
    app.config["INTERVALS_ICU_CLIENT"] = HistoryClient([_ride(day=date.today() - timedelta(days=30))])
    response = client.post("/api/intervals/backfill")
    assert response.status_code == 200
    assert response.get_json()["activities_added"] == 1

    app.config["INTERVALS_ICU_CLIENT"] = HistoryClient(fail_on_call=1)
    assert client.post("/api/intervals/backfill").status_code == 502
