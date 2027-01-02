"""API-Endpunkte der Passliste: Paesse, Ziele, eigene Paesse."""

from flask import Blueprint, jsonify, request

from backend.api.common import ApiError
from backend.extensions import db
from backend.models.passes import CUSTOM_KEY_PREFIX, CustomPass, PassGoal
from backend.services.pass_catalog import all_passes

passes_bp = Blueprint("passes", __name__, url_prefix="/api/passes")

KINDS = ("pass", "sackgasse")
MAX_NAME_LENGTH = 80
MAX_REGION_LENGTH = 20
MIN_ELEVATION_M, MAX_ELEVATION_M = 100, 4000


def _json_object() -> dict:
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("JSON-Objekt erwartet", 400)
    return payload


def _text(payload: dict, key: str, label: str, max_length: int) -> str:
    value = payload.get(key)
    text = value.strip() if isinstance(value, str) else ""
    if not 1 <= len(text) <= max_length:
        raise ApiError(f"{label}: Text mit 1–{max_length} Zeichen erforderlich", 400)
    return text


def _find(key: str) -> dict:
    entry = next((p for p in all_passes() if p["key"] == key), None)
    if entry is None:
        raise ApiError("Pass nicht gefunden", 404)
    return entry


@passes_bp.get("")
def list_passes():
    """Alle Paesse mit Status (offen, ziel), hoechster zuerst."""
    return jsonify(all_passes()), 200


@passes_bp.put("/<key>/goal")
def set_goal(key: str):
    """Markiert einen Pass als Ziel oder nimmt ihn heraus. Body: {"goal": true|false}."""
    goal = _json_object().get("goal")
    if not isinstance(goal, bool):
        raise ApiError("goal: true oder false erforderlich", 400)
    _find(key)
    existing = db.session.get(PassGoal, key)
    if goal and existing is None:
        db.session.add(PassGoal(pass_key=key))
    elif not goal and existing is not None:
        db.session.delete(existing)
    db.session.commit()
    return jsonify(_find(key)), 200


@passes_bp.post("")
def create_pass():
    """Legt einen eigenen Pass an (name, elevation_m, region, kind) und markiert ihn als Ziel."""
    payload = _json_object()
    name = _text(payload, "name", "Name", MAX_NAME_LENGTH)
    region = _text(payload, "region", "Region", MAX_REGION_LENGTH).upper()
    elevation = payload.get("elevation_m")
    if (
        isinstance(elevation, bool)
        or not isinstance(elevation, int)
        or not MIN_ELEVATION_M <= elevation <= MAX_ELEVATION_M
    ):
        raise ApiError(f"Höhe: ganze Zahl von {MIN_ELEVATION_M} bis {MAX_ELEVATION_M} m erforderlich", 400)
    kind = payload.get("kind", "pass")
    if kind not in KINDS:
        raise ApiError(f"kind muss einer von {', '.join(KINDS)} sein", 400)
    if any(p["name"].casefold() == name.casefold() for p in all_passes()):
        raise ApiError(f"{name} steht schon in der Liste", 409)
    custom = CustomPass(name=name, elevation_m=elevation, region=region, kind=kind)
    db.session.add(custom)
    db.session.flush()  # vergibt die id fuer den Schluessel
    db.session.add(PassGoal(pass_key=custom.key))
    db.session.commit()
    return jsonify(_find(custom.key)), 201


@passes_bp.delete("/<key>")
def delete_pass(key: str):
    """Loescht einen eigenen Pass samt Ziel; Paesse der festen Liste bleiben."""
    if not _find(key)["custom"]:
        raise ApiError("nur eigene Pässe lassen sich löschen", 400)
    custom = db.session.get(CustomPass, int(key.removeprefix(CUSTOM_KEY_PREFIX)))
    goal = db.session.get(PassGoal, key)
    if goal is not None:
        db.session.delete(goal)
    db.session.delete(custom)
    db.session.commit()
    return "", 204
