"""API-Endpunkt fuer das tagesaktuelle Rad-/Ernaehrungs-Ziel."""

import logging
from datetime import date, timedelta

from flask import Blueprint, jsonify, request

from backend.api.common import parse_day, require_profile
from backend.extensions import db
from backend.models.food import FoodLogEntry
from backend.services.day_plan import BLOCK_EVENING, BLOCK_MIDDAY, PlanError, build_plan, load_plan_data
from backend.services.training_calendar import ensure_week

logger = logging.getLogger(__name__)

plan_bp = Blueprint("plan", __name__, url_prefix="/api/plan")

MAX_OVERVIEW_DAYS = 62


@plan_bp.get("/today")
def get_today_plan():
    """Berechnet Rad-Zonen und Ernaehrungsziel fuer heute.

    Ohne Query-Parameter kommen die Trainingsparameter aus dem Trainingskalender (geplant bzw.
    Ist-Werte der Rueckmeldung) und die Antwort enthaelt den aufgeloesten Tag unter `training`.
    Mit Query-Parametern (dann alle Pflicht) gilt die manuelle Eingabe:
        cycling_hours: geplante Radzeit heute (float, z.B. "1.5").
        cycling_intensity: eine von CyclingIntensity.
        strength_sessions: Anzahl Krafteinheiten heute (int).
        day_type: eine von DayType (fuer die Makro-Periodisierung).
    """
    try:
        return jsonify(build_plan(date.today(), dict(request.args) or None)), 200
    except PlanError as exc:
        return jsonify({"error": exc.message}), exc.status


@plan_bp.get("/days")
def get_days_overview():
    """Soll und Ist je Tag fuer einen Zeitraum (?from=YYYY-MM-DD&to=YYYY-MM-DD, hoechstens 62 Tage).

    Soll ist None, wenn fuer den Tag kein Ziel berechenbar ist (kein Profil/Check-in, vor Programmstart);
    Ist ist None ohne gegessene Zufuhr, planned ist None ohne vorgeplante Eintraege.
    """
    try:
        start = date.fromisoformat(request.args["from"])
        end = date.fromisoformat(request.args["to"])
    except (KeyError, ValueError):
        return jsonify({"error": "from und to erwartet (YYYY-MM-DD)"}), 400
    if end < start or (end - start).days >= MAX_OVERVIEW_DAYS:
        return jsonify({"error": f"Zeitraum muss 1 bis {MAX_OVERVIEW_DAYS} Tage umfassen"}), 400

    data = load_plan_data(start, end)
    eaten = {
        day: {"kcal": d.kcal, "protein_g": d.protein_g, "carbs_g": d.carbs_g, "fat_g": d.fat_g}
        for day, d in data.intake.items()
    }
    planned: dict[date, dict] = {}
    for entry in FoodLogEntry.query.filter(
        FoodLogEntry.entry_date >= start, FoodLogEntry.entry_date <= end, FoodLogEntry.status == "planned"
    ).all():
        total = planned.setdefault(entry.entry_date, {"kcal": 0.0, "protein_g": 0.0, "carbs_g": 0.0, "fat_g": 0.0})
        for key in total:
            total[key] += getattr(entry, key)
    days = []
    for offset in range((end - start).days + 1):
        current = start + timedelta(days=offset)
        try:
            plan = build_plan(current, data=data)
            target = {"kcal": plan["nutrition"]["target_kcal"], **{k: plan["macros"][k] for k in ("protein_g", "carbs_g", "fat_g")}}
        except PlanError:
            target = None
        days.append({"date": current.isoformat(), "target": target, "eaten": eaten.get(current),
                     "planned": planned.get(current)})
    return jsonify({"from": start.isoformat(), "to": end.isoformat(), "days": days}), 200


@plan_bp.put("/<day>/training-block")
def set_training_block(day: str):
    """Setzt den Trainingsblock eines Tages: {"block": "midday" | "evening" | null}; null = Standard aus dem Profil."""
    parsed = parse_day(day)
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or "block" not in payload or payload["block"] not in (None, BLOCK_MIDDAY, BLOCK_EVENING):
        return jsonify({"error": "block muss 'midday', 'evening' oder null sein"}), 400
    profile = require_profile()
    if parsed < date.today() or parsed < profile.program_start_date:
        return jsonify({"error": "nur heutige und künftige Tage ab Programmstart anpassbar"}), 400
    row = next(r for r in ensure_week(profile, parsed) if r.day_date == parsed)
    row.training_block = payload["block"]
    db.session.commit()
    return jsonify(build_plan(parsed)), 200


@plan_bp.get("/<day>")
def get_day_plan(day: str):
    """Ziel eines beliebigen Tages (YYYY-MM-DD), Gewicht = neuester Check-in bis zu diesem Tag."""
    parsed = parse_day(day)
    try:
        return jsonify(build_plan(parsed)), 200
    except PlanError as exc:
        return jsonify({"error": exc.message}), exc.status
