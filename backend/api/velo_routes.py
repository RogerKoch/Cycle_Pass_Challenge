"""API-Endpunkte der Velo-Seite (Uebersicht und Monatskalender)."""

import re
from datetime import date

from flask import Blueprint, jsonify, request

from backend.integrations.intervals_icu import STATE_HISTORY_LOADED, configured_client, get_state
from backend.models.user_profile import UserProfile
from backend.services.ride_detail import ride_detail
from backend.services.velo_dashboard import month, overview, power_curve

velo_bp = Blueprint("velo", __name__, url_prefix="/api/velo")

MONTH_PATTERN = re.compile(r"(20\d{2})-(0[1-9]|1[0-2])")


@velo_bp.get("/overview")
def get_overview():
    """Kacheln und Verlaeufe ueber 12 Monate samt Stand der intervals.icu-Anbindung."""
    profile = UserProfile.query.first()
    if profile is None:
        return jsonify({"error": "kein Profil vorhanden"}), 404
    return jsonify({
        **overview(profile, date.today()),
        "intervals": {
            "configured": configured_client() is not None,
            "history_loaded_at": get_state(STATE_HISTORY_LOADED),
        },
    }), 200


@velo_bp.get("/power-curve")
def get_power_curve():
    """Leistungskurve ?from=&to= (JJJJ-MM-TT, hoechstens ein Jahr) gegen den gleich langen Zeitraum davor."""
    try:
        first = date.fromisoformat(request.args.get("from", ""))
        last = date.fromisoformat(request.args.get("to", ""))
    except ValueError:
        return jsonify({"error": "from und to erwartet (JJJJ-MM-TT)"}), 400
    if not (first.year >= 2000 and first <= last and (last - first).days <= 366):
        return jsonify({"error": "Zeitraum ungültig (höchstens ein Jahr, ab 2000)"}), 400
    return jsonify(power_curve(configured_client(), first, last)), 200


@velo_bp.get("/month/<month_id>")
def get_month(month_id: str):
    """Kalendertage eines Monats (YYYY-MM)."""
    profile = UserProfile.query.first()
    if profile is None:
        return jsonify({"error": "kein Profil vorhanden"}), 404
    match = MONTH_PATTERN.fullmatch(month_id)
    if match is None:
        return jsonify({"error": "Monat erwartet (YYYY-MM)"}), 400
    days = month(profile, int(match[1]), int(match[2]), date.today())
    return jsonify({"month": month_id, "days": days}), 200


def _ride_response(icu_id: str, reload: bool):
    profile = UserProfile.query.first()
    if profile is None:
        return jsonify({"error": "kein Profil vorhanden"}), 404
    data = ride_detail(profile, icu_id, configured_client(), reload)
    if data is None:
        return jsonify({"error": "Fahrt nicht gefunden"}), 404
    return jsonify(data), 200


@velo_bp.get("/ride/<icu_id>")
def get_ride(icu_id: str):
    """Eine Fahrt samt Verlaufsdaten (beim ersten Mal von intervals.icu)."""
    return _ride_response(icu_id, reload=False)


@velo_bp.post("/ride/<icu_id>/reload")
def reload_ride(icu_id: str):
    """Verlaufsdaten neu von intervals.icu holen."""
    return _ride_response(icu_id, reload=True)
