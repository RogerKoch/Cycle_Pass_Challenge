"""Flask-Application-Factory."""

import logging

from flask import Flask, send_from_directory
from sqlalchemy import inspect, text

from backend.config import INSTANCE_DIR, REPO_ROOT, Config
from backend.extensions import db

logger = logging.getLogger(__name__)

# Spalten, die nach dem ersten Deploy dazukamen: create_all() legt sie in bestehenden Tabellen nicht an.
# (Tabelle, Spalte, DDL-Typ inkl. Default)
_ADDED_COLUMNS: list[tuple[str, str, str]] = [
    ("user_profile", "activity_level", "VARCHAR(20) NOT NULL DEFAULT 'buero'"),
    ("user_profile", "strength_focus", "VARCHAR(20) NOT NULL DEFAULT 'none'"),
    ("user_profile", "benchmark_interval_weeks", "INTEGER NOT NULL DEFAULT 4"),
    ("user_profile", "equipment_missing", "VARCHAR(100) NOT NULL DEFAULT ''"),
    ("user_profile", "equipment_profile", "VARCHAR(20) NOT NULL DEFAULT 'bodyweight'"),
    ("user_profile", "evening_training_days", "VARCHAR(20) NOT NULL DEFAULT '1,2,3,4'"),
    ("user_profile", "target_weight_kg", "FLOAT"),
    ("user_profile", "rest_weekday", "INTEGER NOT NULL DEFAULT 4"),  # bestehende Wochen haben Freitag als Ruhetag
    ("user_profile", "sex", "VARCHAR(1) NOT NULL DEFAULT 'm'"),
    ("user_profile", "sport", "VARCHAR(10) NOT NULL DEFAULT 'cycling'"),
    ("user_profile", "base_kcal", "FLOAT"),
    ("user_profile", "base_protein_g", "FLOAT"),
    ("user_profile", "base_carbs_g", "FLOAT"),
    ("user_profile", "base_fat_g", "FLOAT"),
    ("user_profile", "base_fiber_g", "FLOAT"),
    ("user_profile", "base_deficit_kcal", "FLOAT"),
    ("user_profile", "max_meal_kcal", "FLOAT DEFAULT 800"),
    ("user_profile", "indoor_months", "VARCHAR(40) NOT NULL DEFAULT '1,2,3,10,11,12'"),
    ("strength_benchmarks", "row_variant", "VARCHAR(12)"),
    ("checkins", "weight_only", "BOOLEAN NOT NULL DEFAULT 0"),
    ("ftp_tests", "source", "VARCHAR(12) NOT NULL DEFAULT 'manual'"),
    ("icu_activities", "ignored", "BOOLEAN NOT NULL DEFAULT 0"),
    ("training_days", "training_block", "VARCHAR(8)"),
    ("food_log_entries", "status", "VARCHAR(10) NOT NULL DEFAULT 'eaten'"),
    ("food_log_entries", "estimate_level", "VARCHAR(10)"),
    ("icu_activities", "trainer", "BOOLEAN"),
    ("icu_activities", "decoupling", "FLOAT"),
    ("icu_activities", "power_hr_z2", "FLOAT"),
    ("icu_activities", "power_hr_z2_mins", "INTEGER"),
    ("icu_activities", "history", "BOOLEAN NOT NULL DEFAULT 0"),
    ("icu_activities", "elevation_gain", "FLOAT"),
    ("icu_activities", "zone_secs", "JSON"),
    ("icu_activities", "hr_zone_secs", "JSON"),
    ("icu_wellness", "ctl", "FLOAT"),
    ("icu_wellness", "atl", "FLOAT"),
]


def add_missing_columns() -> None:
    """Ergaenzt fehlende Spalten aus _ADDED_COLUMNS in bestehenden Tabellen (idempotent)."""
    inspector = inspect(db.engine)
    for table, column, ddl in _ADDED_COLUMNS:
        if column not in {c["name"] for c in inspector.get_columns(table)}:
            db.session.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))
            logger.info("Spalte %s.%s ergaenzt", table, column)
    db.session.commit()

FRONTEND_DIR = REPO_ROOT / "frontend" / "heute"
PROFILE_DIR = REPO_ROOT / "frontend" / "profil"
CHECKINS_DIR = REPO_ROOT / "frontend" / "checkins"
NUTRITION_DIR = REPO_ROOT / "frontend" / "ernaehrung"
TRAINING_DIR = REPO_ROOT / "frontend" / "training"
VELO_DIR = REPO_ROOT / "frontend" / "velo"
HELP_DIR = REPO_ROOT / "frontend" / "hilfe"
SHARED_DIR = REPO_ROOT / "frontend" / "shared"


def create_app(config_class: type[Config] = Config) -> Flask:
    """Erstellt und konfiguriert die Flask-App.

    Args:
        config_class: Konfigurationsklasse (Config fuer normalen Betrieb,
            TestConfig fuer Tests).

    Returns:
        Konfigurierte Flask-App mit registrierten Extensions und Blueprints.
    """
    app = Flask(
        __name__,
        static_folder=str(FRONTEND_DIR),
        static_url_path="",
        instance_path=str(INSTANCE_DIR),
        instance_relative_config=True,
    )
    app.config.from_object(config_class)
    if not app.config.get("TESTING"):
        app.config.from_pyfile("config.py", silent=True)
    if app.config.get("PASSWORD_HASH") and not app.config.get("SECRET_KEY"):
        raise RuntimeError("PASSWORD_HASH gesetzt, aber SECRET_KEY fehlt (instance/config.py)")

    @app.get("/")
    def index():
        """Liefert die Startseite Heute."""
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/profil/")
    @app.get("/profil/<path:filename>")
    def profile_page(filename: str = "index.html"):
        """Liefert die Profil-Seite (Profil, intervals.icu, Startwerte, Messwerte)."""
        return send_from_directory(PROFILE_DIR, filename)

    @app.get("/checkins/")
    @app.get("/checkins/<path:filename>")
    def checkins_page(filename: str = "index.html"):
        """Liefert die Check-in-Seite (Check-in, Fragebogen, Review, FTP-Test, Kraft-Benchmark)."""
        return send_from_directory(CHECKINS_DIR, filename)

    @app.get("/ernaehrung/")
    @app.get("/ernaehrung/<path:filename>")
    def nutrition(filename: str = "index.html"):
        """Liefert die mobile Ernaehrungs-Seite (PWA)."""
        return send_from_directory(NUTRITION_DIR, filename)

    @app.get("/training/")
    @app.get("/training/<path:filename>")
    def training(filename: str = "index.html"):
        """Liefert die mobile Trainings-Seite (PWA)."""
        return send_from_directory(TRAINING_DIR, filename)

    @app.get("/velo/")
    @app.get("/velo/<path:filename>")
    def velo_page(filename: str = "index.html"):
        """Liefert die Velo-Seite (Formstand, Kalender, Verlaeufe)."""
        return send_from_directory(VELO_DIR, filename)

    @app.get("/hilfe/")
    @app.get("/hilfe/<path:filename>")
    def help_page(filename: str = "index.html"):
        """Liefert die Erklaer-Seite (Begriffe, Formeln, Regeln)."""
        return send_from_directory(HELP_DIR, filename)

    @app.get("/shared/<path:filename>")
    def shared_files(filename: str):
        """Liefert Stylesheet und Navigation, die alle Seiten teilen."""
        return send_from_directory(SHARED_DIR, filename)

    db.init_app(app)
    from backend.shared_foods import copy_legacy_tables, register_shared_foods

    register_shared_foods(app)

    from backend.api.admin_routes import admin_bp
    from backend.api.baseline_routes import baseline_bp
    from backend.api.benchmark_routes import benchmarks_bp
    from backend.api.calendar_routes import calendar_bp
    from backend.api.checkin_routes import checkins_bp
    from backend.api.day_comment_routes import day_comments_bp
    from backend.api.event_routes import events_bp
    from backend.api.exercise_routes import exercises_bp
    from backend.api.food_log_routes import food_log_bp
    from backend.api.food_routes import foods_bp
    from backend.api.intake_routes import intake_bp
    from backend.api.meal_template_routes import meal_templates_bp
    from backend.api.nutrition_review_routes import nutrition_review_bp
    from backend.api.plan_routes import plan_bp
    from backend.api.profile_routes import profile_bp
    from backend.api.intervals_routes import intervals_bp
    from backend.api.review_routes import review_bp
    from backend.api.velo_routes import velo_bp

    app.register_blueprint(profile_bp)
    app.register_blueprint(checkins_bp)
    app.register_blueprint(baseline_bp)
    app.register_blueprint(intake_bp)
    app.register_blueprint(plan_bp)
    app.register_blueprint(nutrition_review_bp)
    app.register_blueprint(foods_bp)
    app.register_blueprint(food_log_bp)
    app.register_blueprint(meal_templates_bp)
    app.register_blueprint(calendar_bp)
    app.register_blueprint(review_bp)
    app.register_blueprint(velo_bp)
    app.register_blueprint(intervals_bp)
    app.register_blueprint(benchmarks_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(exercises_bp)
    app.register_blueprint(day_comments_bp)
    app.register_blueprint(admin_bp)

    from backend.auth import register_auth
    from backend.backup import backup_db_command
    from backend.integrations.blv_import import import_blv_command
    from backend.integrations.sport_products_import import import_sport_products_command

    register_auth(app)

    app.cli.add_command(import_blv_command)
    app.cli.add_command(import_sport_products_command)
    app.cli.add_command(backup_db_command)

    if not app.config.get("TESTING"):
        with app.app_context():
            db.create_all()
            add_missing_columns()
            copy_legacy_tables()

    return app
