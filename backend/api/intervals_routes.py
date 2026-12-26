"""API-Endpunkte fuer den intervals.icu-Import (Status, Sync)."""

import logging
import threading
from dataclasses import asdict
from datetime import date, datetime, timezone

from flask import Blueprint, jsonify, request

from backend.extensions import db
from backend.integrations.intervals_icu import (
    STATE_LAST_ERROR,
    STATE_LAST_SYNC,
    IcuError,
    backfill,
    configured_client,
    get_state,
    is_stale,
    sync,
)
from backend.models.intervals import IcuActivity, IcuWellness
from backend.models.user_profile import UserProfile
from backend.services.training_calendar import push_planned_workouts

logger = logging.getLogger(__name__)

intervals_bp = Blueprint("intervals", __name__, url_prefix="/api/intervals")

# verhindert parallele Syncs im selben Prozess (doppelte Zeilen/Check-ins)
_sync_lock = threading.Lock()


@intervals_bp.get("/status")
def get_status():
    """Konfiguriert?, letzter Sync, letzter Fehler, Anzahl importierter Datensaetze."""
    return jsonify({
        "configured": configured_client() is not None,
        "last_sync": get_state(STATE_LAST_SYNC),
        "last_error": get_state(STATE_LAST_ERROR),
        "activities": IcuActivity.query.filter(IcuActivity.ignored.is_(False)).count(),
        "wellness_days": IcuWellness.query.count(),
    }), 200


@intervals_bp.delete("/activities/<icu_id>")
def remove_activity(icu_id: str):
    """Blendet eine importierte Aktivitaet lokal aus; spaetere Syncs bringen sie nicht zurueck.

    In intervals.icu/Garmin bleibt die Aktivitaet unveraendert.
    """
    activity = IcuActivity.query.filter_by(icu_id=icu_id).first()
    if activity is None:
        return jsonify({"error": "Aktivität nicht gefunden"}), 404
    activity.ignored = True
    db.session.commit()
    return jsonify({"removed": icu_id}), 200


def sync_and_push(client) -> tuple[dict, int]:
    """Import der letzten 14 Tage und Push der Workouts der naechsten 7 Tage (Route und Stunden-Job).

    Returns:
        (Antwort-Payload, HTTP-Status). Muss im App-Kontext laufen.
    """
    if not _sync_lock.acquire(blocking=False):
        return {"synced": False, "error": None, "busy": True}, 200
    try:
        try:
            result = sync(client, date.today())
        except IcuError as exc:
            return {"synced": False, "error": str(exc)}, 502
        pushed, push_error = None, None
        profile = UserProfile.query.first()
        if profile is not None:
            try:
                pushed = push_planned_workouts(profile)
            except IcuError as exc:
                push_error = str(exc)
        return {
            "synced": True,
            "error": None,
            **asdict(result),
            "workouts_pushed": pushed.upserted if pushed else 0,
            "push_error": push_error,
        }, 200
    finally:
        _sync_lock.release()


@intervals_bp.post("/backfill")
def run_backfill():
    """Holt einmalig bis zu 12 Monate Historie (nur fuer Auswertungen, siehe `backfill`)."""
    client = configured_client()
    if client is None:
        return jsonify({"loaded": False, "error": "intervals.icu nicht konfiguriert (INTERVALS_ICU_API_KEY)"}), 409
    if not _sync_lock.acquire(blocking=False):
        return jsonify({"loaded": False, "error": None, "busy": True}), 200
    try:
        result = backfill(client, date.today())
    except IcuError as exc:
        return jsonify({"loaded": False, "error": str(exc)}), 502
    finally:
        _sync_lock.release()
    return jsonify({"loaded": True, "error": None, **asdict(result)}), 200


@intervals_bp.post("/sync")
def run_sync():
    """Synchronisiert die letzten 14 Tage und schickt die Workouts der naechsten 7 Tage an intervals.icu.

    `?if_stale=1`: nur, wenn der letzte Sync > 30 min her ist.
    """
    client = configured_client()
    if client is None:
        return jsonify({"synced": False, "error": "intervals.icu nicht konfiguriert (INTERVALS_ICU_API_KEY)"}), 409
    if request.args.get("if_stale") and not is_stale(datetime.now(timezone.utc)):
        return jsonify({"synced": False, "error": None}), 200
    payload, status = sync_and_push(client)
    return jsonify(payload), status
