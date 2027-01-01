"""Verpflegung waehrend der Fahrt: gegessene Kohlenhydrate pro Stunde gegen das Ziel der Essen-Seite. Liest nur."""

from datetime import date

from backend.models.food import FoodLogEntry
from backend.services.day_plan import PlanData, PlanError, build_plan, load_plan_data

MEAL_INTRA = "intra"
STATUS_EATEN = "eaten"


def _entries(first: date, last: date) -> dict[date, list[FoodLogEntry]]:
    """Eintraege «Während dem Training» je Tag."""
    rows = FoodLogEntry.query.filter(
        FoodLogEntry.meal == MEAL_INTRA, FoodLogEntry.entry_date >= first, FoodLogEntry.entry_date <= last
    )
    result: dict[date, list[FoodLogEntry]] = {}
    for row in rows:
        result.setdefault(row.entry_date, []).append(row)
    return result


def _day(day: date, rides: int, entries: list[FoodLogEntry], data: PlanData) -> dict | None:
    """Verpflegung eines Tages; None ohne Tagesplan, ohne Fahrzeit oder mit nachimportierter Fahrt."""
    if rides != sum(record.is_ride for record in data.calendar.records.get(day, [])):
        return None  # Nachimport: der Tagesplan kennt die Fahrt nicht, Dauer und Ziel waeren falsch
    try:
        plan = build_plan(day, data=data, create_week=False)
    except PlanError:
        return None
    minutes, fueling = plan["fueling_minutes"], plan["fueling"]
    if not minutes:
        return None
    eaten = [entry.carbs_g for entry in entries if entry.status == STATUS_EATEN]
    grams = sum(eaten) if eaten else None
    per_hour = None if grams is None else round(grams * 60 / minutes)
    target = None
    if fueling["carbs_g_per_hour_max"] > 0:
        target = {
            "low": fueling["carbs_g_per_hour_min"], "high": fueling["carbs_g_per_hour_max"],
            "grams_low": fueling["carbs_g_total_min"], "grams_high": fueling["carbs_g_total_max"],
        }
    return {
        "date": day.isoformat(),
        "minutes": minutes,
        "rides": rides,  # 0 = nur Rueckmeldung, ohne Aufzeichnung
        "grams": grams,
        "per_hour": per_hour,  # None = nicht erfasst
        "planned_only": bool(entries) and not eaten,
        "target": target,  # None = Wasser reicht
        "reached": None if target is None or per_hour is None else per_hour >= target["low"],
    }


def fueling_series(rides: dict[date, int], start: date) -> list[dict]:
    """Ein Punkt je Fahrtag mit Kohlenhydrat-Ziel, ab dem ersten gegessenen Eintrag «Während dem Training».

    Args:
        rides: Anzahl aufgezeichneter Fahrten je Fahrtag (0 = laut Rueckmeldung).
        start: erster gewuenschter Tag.

    Returns:
        Punkte nach Datum; leer ganz ohne Eintraege.
    """
    first_entry = FoodLogEntry.query.filter_by(meal=MEAL_INTRA, status=STATUS_EATEN).order_by(
        FoodLogEntry.entry_date
    ).first()
    days = sorted(day for day in rides if first_entry and day >= max(start, first_entry.entry_date))
    if not days:
        return []
    entries, data = _entries(days[0], days[-1]), load_plan_data(days[0], days[-1])
    points = [_day(day, rides[day], entries.get(day, []), data) for day in days]
    return [p for p in points if p and p["target"]]


def ride_fueling(day: date, rides: int) -> dict | None:
    """Verpflegung am Tag einer Fahrt; None, wenn es weder ein Ziel noch einen gegessenen Eintrag gibt.

    Args:
        day: Tag der Fahrt.
        rides: Anzahl Fahrten an dem Tag (das Protokoll kennt nur den Tag).

    Returns:
        Punkt wie in `fueling_series`.
    """
    point = _day(day, rides, _entries(day, day).get(day, []), load_plan_data(day, day))
    return point if point and (point["target"] or point["grams"] is not None) else None
