"""Passliste: feste Paesse aus data/passes.json, eigene Paesse und Ziele aus der DB."""

import json
from functools import lru_cache

from backend.config import REPO_ROOT
from backend.models.passes import CustomPass, PassGoal

PASSES_FILE = REPO_ROOT / "data" / "passes.json"
STATUS_OPEN = "offen"
STATUS_GOAL = "ziel"


@lru_cache(maxsize=1)
def listed_passes() -> tuple[dict, ...]:
    """Die Paesse der festen Liste (nicht veraendern, das Ergebnis ist gecacht)."""
    return tuple(json.loads(PASSES_FILE.read_text(encoding="utf-8")))


def _custom_as_dict(custom: CustomPass) -> dict:
    return {
        "key": custom.key,
        "name": custom.name,
        "elevation_m": custom.elevation_m,
        "region": custom.region,
        "kind": custom.kind,
        "url_paesse_info": None,
        "url_quaeldich": None,
    }


def all_passes() -> list[dict]:
    """Feste und eigene Paesse mit Status, hoechster zuerst."""
    goals = {goal.pass_key for goal in PassGoal.query.all()}
    passes = [{**p, "custom": False} for p in listed_passes()]
    passes += [{**_custom_as_dict(c), "custom": True} for c in CustomPass.query.all()]
    for entry in passes:
        entry["status"] = STATUS_GOAL if entry["key"] in goals else STATUS_OPEN
    return sorted(passes, key=lambda p: (-p["elevation_m"], p["name"]))
