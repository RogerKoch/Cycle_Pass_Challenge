"""W/kg im Verlauf und groesster Tag (docs/specs/2026-12-30-velo-fortschritt.md)."""

import json
import shutil
import subprocess
from datetime import date, timedelta
from pathlib import Path

import pytest

from backend.engine import velo_metrics as metrics
from backend.engine.week_plan import week_start
from backend.extensions import db
from backend.models.checkins import Checkin
from backend.models.ftp_tests import FtpTest
from backend.models.intervals import IcuActivity
from backend.models.training_days import TrainingDay
from backend.models.user_profile import UserProfile

TODAY = date.today()
DAY = timedelta(days=1)
MONDAY = week_start(TODAY) - timedelta(days=14)
CHARTS_JS = Path(__file__).parents[2] / "frontend" / "velo" / "charts.js"


@pytest.fixture()
def profile(app):
    row = UserProfile(age=49, height_cm=173, program_start_date=TODAY - timedelta(days=60))
    db.session.add(row)
    db.session.commit()
    return row


def add(*rows):
    db.session.add_all(rows)
    db.session.commit()


def ride(icu_id, day, hours, **kwargs):
    return IcuActivity(icu_id=icu_id, day=day, moving_seconds=hours * 3600, **{"type": "Ride", **kwargs})


def checkin(days_ago, weight):
    return Checkin(checkin_date=TODAY - timedelta(days=days_ago), weight_kg=weight, bodyfat_pct=20, muscle_kg=35)


def ftp(days_ago, watts, **kwargs):
    return FtpTest(test_date=TODAY - timedelta(days=days_ago), best_1min_power_watts=300, ftp_watts=watts, **kwargs)


def element(client, name):
    return client.get("/api/velo/overview").get_json()[name]


def week(client, monday):
    return next(p for p in element(client, "biggest_day")["points"] if p["date"] == monday.isoformat())


# --- W/kg im Verlauf ---

def test_weight_is_the_mean_of_14_days_up_to_the_last_checkin():
    weights = {TODAY - 20 * DAY: 73, TODAY - 10 * DAY: 72, TODAY: 71}
    series = metrics.wkg_series({TODAY - 30 * DAY: 230}, weights, TODAY - 20 * DAY, TODAY + 30 * DAY)
    assert {p["date"]: p["weight"] for p in series}[TODAY] == 71.5
    assert series[-1]["weight"] == 71.5  # 30 Tage ohne neuen Check-in aendern nichts
    assert series[-1]["value"] == 230 / 71.5


@pytest.mark.parametrize(("days", "mean"), [(13, 72), (14, 71)])
def test_weight_window_includes_the_day_of_the_checkin(days, mean):
    series = metrics.wkg_series({TODAY: 230}, {TODAY - days * DAY: 73, TODAY: 71}, TODAY, TODAY)
    assert series[0]["weight"] == mean


def test_wkg_starts_when_both_values_exist():
    series = metrics.wkg_series({TODAY - 5 * DAY: 230}, {TODAY - 3 * DAY: 72}, TODAY - 10 * DAY, TODAY)
    assert [p["date"] for p in series] == [TODAY - i * DAY for i in (3, 2, 1, 0)]
    assert [p["measured"] for p in series] == [True, False, False, False]
    assert metrics.wkg_series({TODAY: 230}, {}, TODAY - DAY, TODAY) == []
    assert metrics.wkg_series({}, {TODAY: 72}, TODAY - DAY, TODAY) == []


def test_overview_uses_the_latest_entry_of_a_day_and_every_ftp_source(client, profile):
    add(checkin(5, 80), ftp(5, 200))
    add(checkin(5, 75), ftp(5, 225, source="intervals"))
    points = element(client, "wkg")["points"]
    assert len(points) == 6
    assert points[-1] == {
        "date": TODAY.isoformat(), "value": 3.0, "ftp": 225, "ftp_date": (TODAY - 5 * DAY).isoformat(),
        "weight": 75.0, "measured": False,
    }


def test_values_from_before_the_shown_year_still_count(client, profile):
    add(checkin(500, 75), ftp(500, 225))
    points = element(client, "wkg")["points"]
    assert len(points) == 366 and points[0]["value"] == 3.0


@pytest.mark.parametrize("row", [checkin, ftp])
def test_wkg_without_ftp_or_weight_explains_itself(client, profile, row):
    add(row(5, 200))
    assert element(client, "wkg") == {
        "points": [], "reason": "Braucht eine FTP und ein Gewicht aus einem Check-in.",
    }


def wkg_changes(pairs):
    """`wkgChange` aus charts.js mit Node rechnen: [vorher, nachher] je (Watt, kg)."""
    points = [[{"ftp": w, "weight": kg, "value": w / kg} for w, kg in pair] for pair in pairs]
    script = f"{CHARTS_JS.read_text(encoding='utf-8')}\nconsole.log(JSON.stringify({json.dumps(points)}.map(([a, b]) => wkgChange(a, b))));"
    result = subprocess.run(["node", "-"], input=script, capture_output=True, encoding="utf-8", check=True, timeout=30)
    return json.loads(result.stdout)


@pytest.mark.skipif(shutil.which("node") is None, reason="Node fehlt")
def test_change_is_split_into_watts_and_weight():
    assert wkg_changes([[(205, 74), (230, 72)]]) == [{"total": 42, "watts": 34, "weight": 8}]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node fehlt")
def test_shown_parts_always_add_up_and_keep_their_sign():
    states = [(w, kg / 10) for w in (200, 201, 205, 230, 249) for kg in (680, 681, 700, 723, 740, 765)]
    pairs = [[a, b] for a in states for b in states] + [[(267, 72), (294, 72)]]  # Rundung an der Kante
    for ((w0, kg0), (w1, kg1)), change in zip(pairs, wkg_changes(pairs), strict=True):
        assert change["watts"] + change["weight"] == change["total"]
        assert change["watts"] * (w1 - w0) >= 0 and change["weight"] * (kg0 - kg1) >= 0
        assert w0 != w1 or change["watts"] == 0
        assert kg0 != kg1 or change["weight"] == 0


# --- Groesster Tag ---

def test_rides_of_one_day_count_as_one_day(client, profile):
    add(ride("a", MONDAY, 1), ride("b", MONDAY, 2, type="VirtualRide"), ride("c", MONDAY + 2 * DAY, 2.5))
    point = week(client, MONDAY)
    assert point["day"] == {
        "date": MONDAY.isoformat(), "hours": 3, "indoor": True, "outdoor": True, "elevation": None,
    }
    assert point["pair"] is None  # Ruhetag dazwischen


def test_pair_across_the_week_change_counts_for_the_second_day(client, profile):
    add(ride("a", MONDAY - DAY, 2), ride("b", MONDAY, 1))
    assert week(client, MONDAY)["pair"] == {
        "from": (MONDAY - DAY).isoformat(), "to": MONDAY.isoformat(), "hours": 3,
    }
    assert week(client, MONDAY - 7 * DAY)["pair"] is None


def test_pair_into_the_first_shown_week_counts(client, profile):
    first = week_start(TODAY - 365 * DAY)
    add(ride("a", first - DAY, 2), ride("b", first, 1))
    assert week(client, first)["pair"]["hours"] == 3


def test_feedback_counts_like_in_the_weekly_hours(client, profile):
    add(
        TrainingDay(day_date=MONDAY, cycling_slot="lang", status="done", actual_minutes=150),
        TrainingDay(day_date=MONDAY + DAY, cycling_slot="lang", status="done", actual_minutes=300),
        ride("a", MONDAY + DAY, 1),  # die Aufzeichnung geht der Rueckmeldung vor
    )
    data = client.get("/api/velo/overview").get_json()
    hours = {p["date"]: p["hours"] for p in data["weeks"]["points"]}
    point = week(client, MONDAY)
    assert point["day"]["hours"] == 2.5 and not point["day"]["indoor"] and not point["day"]["outdoor"]
    assert point["pair"]["hours"] == 3.5 == hours[MONDAY.isoformat()]
    assert all(p["day"] is None or p["day"]["hours"] <= hours[p["date"]] for p in data["biggest_day"]["points"])


def test_elevation_of_the_day_counts_outdoor_rides_only(client, profile):
    add(ride("a", MONDAY, 1, elevation_gain=500), ride("b", MONDAY, 1, type="VirtualRide", elevation_gain=900),
        ride("c", MONDAY + 7 * DAY, 1, type="VirtualRide", elevation_gain=900))
    assert week(client, MONDAY)["day"]["elevation"] == 500
    assert week(client, MONDAY + 7 * DAY)["day"]["elevation"] is None


def test_biggest_day_without_rides_explains_itself(client, profile):
    assert element(client, "biggest_day") == {"points": [], "reason": "Noch keine Fahrten."}
