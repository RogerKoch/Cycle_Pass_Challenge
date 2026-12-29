"""Baseline-Werte aufloesen: Messwert vor Schaetzwert."""

from backend.engine.baseline import BASELINE_FIELDS, DEFAULT_TARGET_BODYFAT_PCT, ResolvedValue, resolve
from backend.engine.nutrition_calc import calculate_bmr
from backend.models.baseline_measurements import BaselineMeasurement
from backend.models.checkins import Checkin
from backend.models.user_profile import UserProfile


def _target_bodyfat_from_weight(profile: UserProfile, checkin: Checkin | None) -> float | None:
    """Ziel-KFA (%) aus einem als Gewicht eingegebenen Ziel und der aktuellen FFM; None wenn nicht sinnvoll."""
    if profile.target_weight_kg is None or checkin is None or not checkin.ffm_kg:
        return None
    bodyfat = 100 * (1 - checkin.ffm_kg / profile.target_weight_kg)
    return bodyfat if 0 < bodyfat < 100 else None


def resolve_baseline(
    profile: UserProfile, checkin: Checkin | None, measurements: list[BaselineMeasurement] | None = None
) -> dict[str, tuple[ResolvedValue, str | None]]:
    """Loest alle Baseline-Felder auf (Messwert vor Schaetzwert).

    Args:
        profile: Nutzerprofil (Alter, Groesse).
        checkin: neuester Check-in (Gewicht, KFA fuer die Schaetzwerte), oder None ohne Check-in.
        measurements: bereits geladene Messwerte; None = aus der DB laden.

    Returns:
        Feldname -> (ResolvedValue, updated_at als ISO-String oder None).
    """
    estimates: dict[str, float | None] = {
        "target_bodyfat_pct": _target_bodyfat_from_weight(profile, checkin) or DEFAULT_TARGET_BODYFAT_PCT,
    }
    estimate_updated_at: dict[str, str] = {}
    if checkin is not None:
        estimates.update(
            rmr_kcal=calculate_bmr(checkin.weight_kg, profile.height_cm, profile.age, profile.sex),
            ffm_kg=checkin.ffm_kg,
            bodyfat_pct=checkin.bodyfat_pct,
        )
        estimate_updated_at = {
            field: checkin.created_at.isoformat() for field in ("rmr_kcal", "ffm_kg", "bodyfat_pct")
        }
    measurements = BaselineMeasurement.query.all() if measurements is None else measurements
    measured = {m.field_name: m for m in measurements}

    result: dict[str, tuple[ResolvedValue, str | None]] = {}
    for field in BASELINE_FIELDS:
        row = measured.get(field)
        resolved = resolve(row.measured_value if row else None, estimates.get(field))
        updated_at = row.updated_at.isoformat() if row else estimate_updated_at.get(field)
        result[field] = (resolved, updated_at)
    return result
