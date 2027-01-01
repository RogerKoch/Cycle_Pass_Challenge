"""Uebersichten laden ihre Daten einmal pro Anfrage: mehr Tage duerfen nicht mehr Abfragen bedeuten."""

from datetime import date, timedelta

import pytest
from sqlalchemy import event

from backend.extensions import db
from backend.models.checkins import Checkin
from backend.models.food import Food, FoodLogEntry, MealTemplate, MealTemplateItem
from backend.models.intervals import IcuActivity
from backend.models.user_profile import UserProfile

TODAY = date.today()


@pytest.fixture()
def count_queries(client):
    """Funktion: Anzahl SQL-Abfragen eines GET."""

    def count(url: str) -> int:
        statements = []

        def record(_conn, _cursor, statement, *_args) -> None:
            statements.append(statement)

        db.session.remove()
        event.listen(db.engine, "before_cursor_execute", record)
        try:
            assert client.get(url).status_code == 200
        finally:
            event.remove(db.engine, "before_cursor_execute", record)
        return len(statements)

    return count


@pytest.fixture()
def profile(app):
    db.session.add(UserProfile(
        age=49, height_cm=173, program_start_date=TODAY - timedelta(days=60),
        base_kcal=2050, base_protein_g=107, base_carbs_g=198, base_fat_g=83,
    ))
    db.session.add(Checkin(checkin_date=TODAY - timedelta(days=60), weight_kg=74, bodyfat_pct=20, muscle_kg=30))
    db.session.commit()


def test_day_overview_queries_do_not_grow_with_the_range(profile, count_queries):
    def url(days: int) -> str:
        return f"/api/plan/days?from={TODAY - timedelta(days=days)}&to={TODAY - timedelta(days=1)}"

    assert count_queries(url(42)) == count_queries(url(7))


def test_nutrition_review_queries_do_not_grow_with_the_range(profile, count_queries):
    for days in range(1, 43):
        db.session.add(FoodLogEntry(
            entry_date=TODAY - timedelta(days=days), meal="mittag", label="Test", kcal=500, protein_g=30, carbs_g=50, fat_g=20,
        ))
    db.session.commit()

    def url(days: int) -> str:
        return f"/api/nutrition/review?from={TODAY - timedelta(days=days)}&to={TODAY - timedelta(days=1)}"

    assert count_queries(url(42)) == count_queries(url(7))


def test_velo_overview_queries_do_not_grow_with_the_number_of_fueled_rides(profile, count_queries):
    def add_day(days: int) -> None:
        day = TODAY - timedelta(days=days)
        db.session.add(IcuActivity(icu_id=f"r{days}", day=day, type="Ride", moving_seconds=5400))
        db.session.add(FoodLogEntry(
            entry_date=day, meal="intra", label="Gel", kcal=200, protein_g=0, carbs_g=50, fat_g=0,
        ))
        db.session.commit()

    add_day(1)
    single = count_queries("/api/velo/overview")
    for days in range(2, 30):
        add_day(days)
    assert count_queries("/api/velo/overview") == single


def test_calendar_month_stays_below_a_fixed_number_of_queries(profile, count_queries):
    assert count_queries(f"/api/calendar/month/{TODAY:%Y-%m}") <= 20


def test_meal_template_queries_do_not_grow_with_the_number_of_templates(app, count_queries):
    def add_template() -> None:
        food = Food(name="Test", search_name="test", source="custom", kcal_100g=1, protein_100g=1, carbs_100g=1, fat_100g=1)
        db.session.add(MealTemplate(name="Vorlage", meal="mittag", items=[MealTemplateItem(food=food, grams=100)]))
        db.session.commit()

    add_template()
    single = count_queries("/api/meal-templates")
    for _ in range(5):
        add_template()
    assert count_queries("/api/meal-templates") == single
