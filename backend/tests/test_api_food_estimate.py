import re
from datetime import date, timedelta
from pathlib import Path

import pytest

from backend.engine.food_calc import Nutrients
from backend.engine.meal_estimate import ESTIMATE_LEVELS, estimate_nutrients
from backend.models.intake import IntakeDay
from backend.tests.test_api_plan import BASE_VALUES, _setup_profile_and_checkin

TODAY = date.today().isoformat()
TARGET = Nutrients(600, 40, 60, 22)


def setup_base(client) -> None:
    _setup_profile_and_checkin(client)
    client.put("/api/profile", json=BASE_VALUES)


def estimate(client, level="normal", meal="abend", day=TODAY):
    body = {"date": day, "level": level}
    if meal is not None:
        body["meal"] = meal
    return client.post("/api/food-log/estimate", json=body)


def day_log(client, day=TODAY) -> dict:
    return client.get(f"/api/food-log/{day}").get_json()


def plan_meals(client, day=TODAY) -> dict:
    return {s["slot"]: s for s in client.get(f"/api/plan/{day}").get_json()["timeline"] if s["kind"] == "meal"}


@pytest.mark.parametrize(("level", "kcal"), [("leicht", 420), ("normal", 600), ("ueppig", 900), ("festessen", 1200)])
def test_levels_scale_kcal_of_the_meal_target(level, kcal):
    assert estimate_nutrients(level, TARGET).kcal == kcal


def test_light_meal_keeps_target_distribution():
    assert estimate_nutrients("leicht", TARGET) == Nutrients(420, 28, 42, 15.4)


@pytest.mark.parametrize(("level", "protein", "carbs"), [("ueppig", 48, 84), ("festessen", 52, 102)])
def test_rich_meals_fill_the_remaining_kcal_with_fat(level, protein, carbs):
    result = estimate_nutrients(level, TARGET)
    assert (result.protein_g, result.carbs_g) == (protein, carbs)
    assert 4 * result.protein_g + 4 * result.carbs_g + 9 * result.fat_g == pytest.approx(result.kcal, abs=1)


def test_estimate_creates_marked_entry_that_counts_as_eaten(client):
    setup_base(client)
    target = plan_meals(client)["abend"]["kcal"]
    response = estimate(client, "ueppig")
    assert response.status_code == 201
    entry = response.get_json()["entries"][0]
    assert (entry["estimate_level"], entry["label"], entry["status"]) == ("ueppig", "≈ Geschätzt: Üppig", "eaten")
    assert entry["kcal"] == pytest.approx(target * 1.5, abs=0.1)
    assert IntakeDay.query.one().kcal == entry["kcal"]


def test_estimating_again_replaces_the_placeholder(client):
    setup_base(client)
    estimate(client, "leicht")
    estimate(client, "festessen")
    assert [e["estimate_level"] for e in day_log(client)["meals"]["abend"]] == ["festessen"]


def test_whole_day_fills_planned_meals_and_keeps_logged_ones(client):
    setup_base(client)
    client.post("/api/food-log", json={"date": TODAY, "meal": "mittag", "kcal": 500,
                                       "protein_g": 30, "carbs_g": 50, "fat_g": 20})
    estimate(client, meal="abend", level="leicht")
    assert estimate(client, "festessen", meal=None).status_code == 201
    meals = day_log(client)["meals"]
    assert [e["kcal"] for e in meals["mittag"]] == [500]
    for slot in plan_meals(client):
        if slot != "mittag":
            assert [e["estimate_level"] for e in meals[slot]] == ["festessen"]
    assert meals["pre"] == meals["post"] == []


def test_future_day_is_planned_and_leaves_intake_untouched(client):
    setup_base(client)
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    assert estimate(client, day=tomorrow).get_json()["entries"][0]["status"] == "planned"
    assert IntakeDay.query.count() == 0


@pytest.mark.parametrize("body", [{"level": "riesig"}, {"meal": "snack"}, {"day": "gestern"}])
def test_invalid_estimate_is_rejected(client, body):
    setup_base(client)
    assert estimate(client, **body).status_code == 400


def test_estimate_needs_base_values(client):
    _setup_profile_and_checkin(client)
    assert estimate(client).status_code == 422


def test_review_counts_days_with_estimates(client):
    setup_base(client)
    client.put("/api/profile", json={"program_start_date": (date.today() - timedelta(days=30)).isoformat()})
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    estimate(client, day=yesterday)
    estimate(client, day=yesterday, meal="mittag")
    assert client.get("/api/nutrition/review").get_json()["days_estimated"] == 1


def quick(client, meal, status="eaten"):
    return client.post("/api/food-log", json={"date": TODAY, "meal": meal, "status": status, "kcal": 500,
                                              "protein_g": 30, "carbs_g": 50, "fat_g": 20})


def test_open_planned_entry_is_never_counted_on_top_of_an_estimate(client):
    setup_base(client)
    quick(client, "abend", "planned")
    assert estimate(client, meal="abend").status_code == 409
    estimate(client, meal=None)
    assert [e["kcal"] for e in day_log(client)["meals"]["abend"]] == [500]


@pytest.mark.parametrize(("logged", "host"), [
    ("post", "abend"),  # Abendtraining: Post steckt im Abendessen
    ("snack", "mittag"),  # Training vor dem Mittag: Snack steckt im Mittagessen
])
def test_whole_day_skips_meal_that_contains_a_logged_slot(client, monkeypatch, logged, host):
    setup_base(client)
    meals = [{"slot": s, "kind": "meal", "label": "Essen (Post-Workout)" if s == "abend" else s,
              "kcal": 500, "protein_g": 30, "carbs_g": 50, "fat_g": 20} for s in ("fruehstueck", "mittag", "abend")]
    monkeypatch.setattr("backend.api.food_log_routes.build_plan", lambda _day: {"timeline": meals})
    quick(client, logged)
    estimate(client, meal=None)
    assert day_log(client)["meals"][host] == []
    assert day_log(client)["meals"]["fruehstueck"]


def test_frontend_preview_uses_the_same_factors_as_the_engine():
    script = (Path(__file__).resolve().parents[2] / "frontend" / "ernaehrung" / "app.js").read_text(encoding="utf-8")
    line = next(row for row in script.splitlines() if row.startswith("const ESTIMATE_LEVELS"))
    found = {level: float(f) for level, f in re.findall(r'\["(\w+)", "[^"]+", ([\d.]+)\]', line)}
    assert found == {level: v.kcal_factor for level, v in ESTIMATE_LEVELS.items()}
