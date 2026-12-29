"""API-Endpunkte fuer Baseline-Werte (estimated -> measured)."""

import logging
import math

from flask import Blueprint, jsonify, request

from backend.api.common import require_profile
from backend.engine.baseline import BASELINE_FIELDS, calculate_rmr_ratio, calculate_target_weight_kg
from backend.extensions import db
from backend.models.baseline_measurements import BaselineMeasurement
from backend.models.checkins import Checkin
from backend.models.user_profile import UserProfile
from backend.services.baseline import resolve_baseline

logger = logging.getLogger(__name__)

baseline_bp = Blueprint("baseline", __name__, url_prefix="/api/baseline")


@baseline_bp.get("")
def get_baseline():
    """Gibt alle Baseline-Felder (Wert, Quelle, Zeitpunkt) und die abgeleiteten Werte zurueck."""
    profile = require_profile()
    checkin = Checkin.query.order_by(Checkin.checkin_date.desc(), Checkin.created_at.desc()).first()

    fields = resolve_baseline(profile, checkin)
    rmr, ffm, target_bf = fields["rmr_kcal"][0], fields["ffm_kg"][0], fields["target_bodyfat_pct"][0]
    has_ffm = ffm.value is not None
    derived = {
        "rmr_ratio": calculate_rmr_ratio(rmr.value, ffm.value) if has_ffm and rmr.value is not None else None,
        "target_weight_kg": calculate_target_weight_kg(ffm.value, target_bf.value) if has_ffm else None,
    }
    return jsonify(
        {
            "fields": {
                name: {"value": r.value, "source": r.source, "updated_at": updated_at}
                for name, (r, updated_at) in fields.items()
            },
            "derived": derived,
        }
    ), 200


@baseline_bp.put("/<field>")
def set_measured_value(field: str):
    """Setzt (oder ueberschreibt) den Messwert eines Baseline-Feldes."""
    if field not in BASELINE_FIELDS:
        return jsonify({"error": f"unbekanntes Feld '{field}'", "allowed": list(BASELINE_FIELDS)}), 400

    body = request.get_json(silent=True) or {}
    try:
        value = float(body["value"])
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"value muss positiv sein, war {value}")
        if field.endswith("_pct") and value >= 100:
            raise ValueError(f"{field} muss unter 100 liegen, war {value}")
    except (KeyError, TypeError, ValueError) as exc:
        return jsonify({"error": f"ungueltiger Messwert: {exc}"}), 400

    if field == "target_bodyfat_pct":
        profile = UserProfile.query.first()
        if profile is not None:
            profile.target_weight_kg = None  # ein Ziel gilt: Prozent ersetzt Gewicht
    row = BaselineMeasurement.query.filter_by(field_name=field).first()
    if row is None:
        row = BaselineMeasurement(field_name=field, measured_value=value)
        db.session.add(row)
    else:
        row.measured_value = value
    db.session.commit()
    return jsonify(
        {"field": field, "value": row.measured_value, "source": "measured", "updated_at": row.updated_at.isoformat()}
    ), 200
