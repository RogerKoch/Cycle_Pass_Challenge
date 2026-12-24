"""Schaetzwerte fuer Essen, das sich nicht erfassen laesst (z. B. Feiertage), relativ zum Mahlzeit-Soll.

Die Faktoren sind eine Annahme, keine Recherche (docs/specs/2026-12-24-schaetz-platzhalter.md).
"""

from dataclasses import dataclass

from backend.engine.food_calc import Nutrients


@dataclass(frozen=True)
class EstimateLevel:
    """Eine Stufe: Faktoren auf das Soll. fat_factor=None: Fett deckt die restlichen kcal."""

    label: str
    kcal_factor: float
    protein_factor: float
    carbs_factor: float
    fat_factor: float | None


ESTIMATE_LEVELS: dict[str, EstimateLevel] = {
    "leicht": EstimateLevel("Leicht", 0.7, 0.7, 0.7, 0.7),
    "normal": EstimateLevel("Normal", 1.0, 1.0, 1.0, 1.0),
    "ueppig": EstimateLevel("Üppig", 1.5, 1.2, 1.4, None),
    "festessen": EstimateLevel("Festessen", 2.0, 1.3, 1.7, None),
}


def estimate_nutrients(level: str, target: Nutrients) -> Nutrients:
    """Skaliert das Mahlzeit-Soll auf eine Stufe.

    Args:
        level: Schluessel aus ESTIMATE_LEVELS.
        target: Soll der Mahlzeit.

    Returns:
        Geschaetzte Naehrwerte, auf eine Nachkommastelle gerundet.
    """
    factors = ESTIMATE_LEVELS[level]
    kcal = target.kcal * factors.kcal_factor
    protein = target.protein_g * factors.protein_factor
    carbs = target.carbs_g * factors.carbs_factor
    if factors.fat_factor is None:
        fat = max(0.0, (kcal - 4 * protein - 4 * carbs) / 9)
    else:
        fat = target.fat_g * factors.fat_factor
    return Nutrients(round(kcal, 1), round(protein, 1), round(carbs, 1), round(fat, 1))
