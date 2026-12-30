from datetime import date, timedelta

import pytest

from backend.engine.ride_analysis import blocks, half_comparison
from backend.engine.ride_streams import condense
from backend.extensions import db
from backend.integrations.intervals_icu import IcuError, parse_intervals, parse_streams, parse_zone_limits
from backend.services import ride_detail
from backend.models.intervals import IcuActivity, IcuRideDetail
from backend.models.user_profile import UserProfile

TODAY = date.today()


class StreamClient:
    def __init__(self, error=None, streams=None):
        self.error = error
        self.calls = 0
        self.streams = streams if streams is not None else {
            "time": [0, 1], "watts": [100, 200], "lat": [46.5, 46.6], "lng": [8.0, 8.1], "altitude": [500, 510],
        }

    def fetch_streams(self, icu_id):
        self.calls += 1
        if self.error:
            raise IcuError(self.error)
        return self.streams

    def fetch_zone_limits(self, icu_id):
        return {"power": [131, 179], "hr": [134, 149]}

    def fetch_intervals(self, icu_id):
        return [
            {"from": 0, "to": 600, "work": False, "watts": 120, "hr": 110},
            {"from": 600, "to": 1200, "work": True, "watts": 210, "hr": 150},
        ]


@pytest.fixture()
def profile(app):
    row = UserProfile(age=49, height_cm=173, program_start_date=TODAY - timedelta(days=30))
    db.session.add(row)
    db.session.commit()


def _ride(app, fake, **kwargs):
    app.config["INTERVALS_ICU_CLIENT"] = fake
    values = {"icu_id": "i1", "day": TODAY, "type": "Ride", "name": "Pass", "moving_seconds": 3600}
    db.session.add(IcuActivity(**{**values, **kwargs}))
    db.session.commit()


def test_condense_averages_values_and_keeps_the_first_time_and_position():
    result = condense({"time": [0, 1, 2, 3], "watts": [100, 200, None, 300], "lat": [None, 1.0, 2.0, 3.0],
                       "heartrate": [None] * 4}, max_points=2)
    assert result == {"time": [0, 2], "watts": [150.0, 300.0], "lat": [1.0, 2.0]}


def test_parse_streams_splits_latlng_and_skips_unknown_types():
    body = [{"type": "time", "data": [0]}, {"type": "latlng", "data": [46.5], "data2": [8.0]},
            {"type": "watts", "data": [None]}, {"type": "temp", "data": [3]}]
    assert parse_streams(body) == {"time": [0], "lat": [46.5], "lng": [8.0], "watts": [None]}


def test_parse_streams_rejects_an_unexpected_body():
    with pytest.raises(IcuError):
        parse_streams({"error": "x"})


def test_second_visit_uses_the_stored_streams(app, client, profile):
    fake = StreamClient()
    _ride(app, fake)
    first = client.get("/api/velo/ride/i1").get_json()
    second = client.get("/api/velo/ride/i1").get_json()
    assert fake.calls == 1 and first["streams"] == second["streams"] and first["streams"]["lat"] == [46.5, 46.6]
    client.post("/api/velo/ride/i1/reload")
    assert fake.calls == 2


def test_indoor_ride_has_no_route(app, client, profile):
    _ride(app, StreamClient(), type="VirtualRide", elevation_gain=900)
    data = client.get("/api/velo/ride/i1").get_json()
    assert set(data["streams"]) == {"time", "watts"} and data["ride"]["elevation_gain"] is None


@pytest.mark.parametrize("fake", [StreamClient(error="HTTP 500"), None])
def test_missing_streams_are_explained_and_not_stored(app, client, profile, fake):
    _ride(app, fake)
    app.config["INTERVALS_ICU_API_KEY"] = None
    data = client.get("/api/velo/ride/i1").get_json()
    assert data["streams"] == {} and data["reason"] and data["ride"]["name"] == "Pass"


@pytest.mark.parametrize("kwargs", [{"ignored": True}, {"type": "Run"}, {"icu_id": "other"}])
def test_hidden_unknown_and_non_cycling_activities_are_not_found(app, client, profile, kwargs):
    _ride(app, StreamClient(), **kwargs)
    assert client.get("/api/velo/ride/i1").status_code == 404


def test_calendar_rides_carry_their_id(app, client, profile):
    _ride(app, StreamClient())
    days = client.get(f"/api/velo/month/{TODAY:%Y-%m}").get_json()["days"]
    assert [r["id"] for d in days for r in d["rides"]] == ["i1"]


def test_empty_answer_is_remembered(app, client, profile):
    fake = StreamClient(streams={})
    _ride(app, fake)
    client.get("/api/velo/ride/i1")
    data = client.get("/api/velo/ride/i1").get_json()
    assert fake.calls == 1 and data["streams"] == {} and data["reason"]


def test_reload_without_data_keeps_the_stored_streams(app, client, profile):
    fake = StreamClient()
    _ride(app, fake)
    client.get("/api/velo/ride/i1")
    fake.streams = {}
    data = client.post("/api/velo/ride/i1/reload").get_json()
    assert data["streams"]["time"] == [0, 1] and data["reason"]


def test_reset_deletes_the_stored_streams(app, client, profile):
    _ride(app, StreamClient())
    client.get("/api/velo/ride/i1")
    assert client.post("/api/admin/reset", json={"confirm": "ZURÜCKSETZEN"}).status_code == 200
    assert IcuRideDetail.query.count() == 0


def test_zone_limits_turn_ftp_percent_into_watts():
    body = {"icu_ftp": 200, "icu_power_zones": [55, 75, 999], "icu_hr_zones": [134, 149]}
    assert parse_zone_limits(body) == {"power": [110, 150, 1998], "hr": [134, 149]}


def test_zone_limits_are_added_to_already_stored_rides(app, client, profile):
    _ride(app, StreamClient())
    client.get("/api/velo/ride/i1")
    row = db.session.get(IcuRideDetail, "i1")
    row.data = {"time": [0, 1]}
    db.session.commit()
    data = client.get("/api/velo/ride/i1").get_json()
    assert data["zone_limits"]["hr"] == [134, 149] and data["streams"] == {"time": [0, 1]}


@pytest.mark.parametrize(("stored", "shown"), [
    ("Zwift - Intervals icu: Rekom-Spin", "Zwift - Rekom-Spin"), ("Intervals.icu: Grundlage", "Grundlage"),
    ("Furka", "Furka"), (None, None),
])
def test_ride_names_drop_the_intervals_prefix(app, client, profile, stored, shown):
    _ride(app, StreamClient(), name=stored)
    assert client.get("/api/velo/ride/i1").get_json()["ride"]["name"] == shown


def test_blocks_get_the_target_only_when_they_match_the_plan():
    intervals = [
        {"from": 0, "to": 905, "work": False}, {"from": 905, "to": 2100, "work": True},
        {"from": 2100, "to": 2102, "work": False}, {"from": 2102, "to": 5000, "work": False},
    ]
    segments = [{"from": 0, "to": 900, "low": 110, "high": 150}, {"from": 900, "to": 2100, "low": 200, "high": 214}]
    result = blocks(intervals, segments)
    assert [(b["low"], b["high"]) for b in result] == [(110, 150), (200, 214), (None, None)]


def test_a_single_block_is_no_table():
    assert blocks([{"from": 0, "to": 3600, "work": False}], []) == []


def test_parse_intervals_rounds_values_and_skips_rows_without_times():
    body = {"icu_intervals": [
        {"type": "WORK", "start_time": 10, "end_time": 70, "average_watts": 200.4, "average_heartrate": None},
        {"type": "WORK", "start_time": None, "end_time": 70},
    ]}
    assert parse_intervals(body) == [{"from": 10, "to": 70, "work": True, "watts": 200, "hr": None}]


def test_ride_page_data_contains_the_blocks(app, client, profile):
    _ride(app, StreamClient())
    data = client.get("/api/velo/ride/i1").get_json()
    assert [b["watts"] for b in data["blocks"]] == [120, 210]


@pytest.mark.parametrize(("seconds", "shown"), [(90 * 60, True), (89 * 60, False)])
def test_halves_explain_the_drift_of_long_rides_even_with_blocks(app, client, profile, monkeypatch, seconds, shown):
    halves = {"first": {"watts": 150, "hr": 128}, "second": {"watts": 150, "hr": 135}}
    monkeypatch.setattr(ride_detail.ride_analysis, "half_comparison", lambda _: halves)
    _ride(app, StreamClient(), moving_seconds=seconds, decoupling=4.2, intensity=65)
    data = client.get("/api/velo/ride/i1").get_json()
    assert len(data["blocks"]) == 2
    assert data["halves"] == (halves if shown else None)


@pytest.mark.parametrize("body", [[], {"icu_intervals": 5}, {"icu_intervals": [None]}])
def test_parse_intervals_rejects_an_unexpected_body(body):
    with pytest.raises(IcuError):
        parse_intervals(body)


class NoIntervals(StreamClient):
    def fetch_intervals(self, icu_id):
        raise IcuError("kaputt")


def test_intervals_are_fetched_later_and_kept_when_reload_fails(app, client, profile, monkeypatch):
    _ride(app, StreamClient())
    monkeypatch.setattr(StreamClient, "fetch_intervals", NoIntervals.fetch_intervals)
    first = client.get("/api/velo/ride/i1").get_json()
    assert first["blocks"] == [] and first["streams"]["time"]
    monkeypatch.undo()
    assert len(client.get("/api/velo/ride/i1").get_json()["blocks"]) == 2
    monkeypatch.setattr(StreamClient, "fetch_intervals", NoIntervals.fetch_intervals)
    assert len(client.post("/api/velo/ride/i1/reload").get_json()["blocks"]) == 2


def test_blocks_carry_the_target_of_the_planned_session(app, client, profile, monkeypatch):
    plan = {"title": "Test", "minutes": 20, "segments": [{"from": 600, "to": 1200, "low": 200, "high": 214}]}
    monkeypatch.setattr(ride_detail, "_planned", lambda *_: plan)
    _ride(app, StreamClient())
    data = client.get("/api/velo/ride/i1").get_json()
    assert [b["low"] for b in data["blocks"]] == [None, 200]


def _steady(times, watts, hr):
    return {"time": times, "watts": [watts(t) for t in times], "heartrate": [hr(t) for t in times]}


def test_halves_are_compared_after_the_warm_up():
    streams = _steady(list(range(0, 2400, 60)), lambda t: 150, lambda t: 90 if t < 600 else (128 if t < 1500 else 135))
    result = half_comparison(streams)
    assert result == {"first": {"watts": 150, "hr": 128}, "second": {"watts": 150, "hr": 135}}


def test_halves_count_coasting_seconds_and_ignore_pauses():
    times = [*range(600, 1200, 20), *range(4800, 5400, 20)]
    result = half_comparison(_steady(times, lambda t: 240 if t % 60 == 0 else 0, lambda t: 130))
    assert result["first"]["watts"] == result["second"]["watts"] == 80


def test_short_rides_and_rides_without_power_have_no_halves():
    assert half_comparison(_steady(list(range(0, 1700, 60)), lambda t: 150, lambda t: 130)) is None
    assert half_comparison({"time": [0, 1], "heartrate": [130, 130]}) is None
