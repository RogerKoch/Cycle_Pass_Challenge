"""Gemeinsame Pruefungen der Routen: Profil vorhanden, Datum gueltig."""

from datetime import date

from flask import Flask, jsonify

from backend.models.user_profile import UserProfile


class ApiError(Exception):
    """Bricht eine Route ab; der Error-Handler antwortet mit {"error": message} und dem Status."""

    def __init__(self, message: str, status: int) -> None:
        super().__init__(message)
        self.message = message
        self.status = status


def require_profile() -> UserProfile:
    """Das Nutzerprofil; ohne Profil antwortet die Route mit 404."""
    profile = UserProfile.query.first()
    if profile is None:
        raise ApiError("kein Profil vorhanden", 404)
    return profile


def parse_day(value: str) -> date:
    """Datum aus der URL (YYYY-MM-DD); ungueltige Werte beantwortet die Route mit 400."""
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ApiError("ungueltiges Datum, erwartet YYYY-MM-DD", 400) from exc


def register_error_handler(app: Flask) -> None:
    """Macht aus ApiError eine JSON-Antwort."""

    @app.errorhandler(ApiError)
    def handle_api_error(exc: ApiError):
        return jsonify({"error": exc.message}), exc.status
