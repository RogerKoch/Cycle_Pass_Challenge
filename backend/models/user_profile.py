"""Nutzerprofil (Einzelperson, kein Multi-User-System)."""

from datetime import date, datetime, timezone

from backend.extensions import db

DEFAULT_INDOOR_MONTHS = "1,2,3,10,11,12"  # Okt–Maerz auf der Rolle


class UserProfile(db.Model):
    """Statische Profildaten. Es existiert immer maximal eine Zeile."""

    __tablename__ = "user_profile"

    id: int = db.Column(db.Integer, primary_key=True)
    age: int = db.Column(db.Integer, nullable=False)
    height_cm: float = db.Column(db.Float, nullable=False)
    program_start_date: date = db.Column(db.Date, nullable=False)
    # Alltags-/Beruf-Stufe, Schluessel aus engine.nutrition_calc.ACTIVITY_LEVELS
    activity_level: str = db.Column(db.String(20), nullable=False, default="buero", server_default="buero")
    # Kraft-Fokus, Schluessel aus engine.strength_sessions.FOCUS_OPTIONS
    strength_focus: str = db.Column(db.String(20), nullable=False, default="none", server_default="none")
    # Kraft-Benchmark alle N Wochen (engine.strength_benchmarks, Standard 4)
    benchmark_interval_weeks: int = db.Column(db.Integer, nullable=False, default=4, server_default="4")
    # Material-Profil, Schluessel aus engine.strength_sessions.EQUIPMENT_PROFILES (bodyweight | bands | neolymp)
    equipment_profile: str = db.Column(db.String(20), nullable=False, default="bodyweight", server_default="bodyweight")
    # veraltet (ersetzt durch equipment_profile), bleibt als ungenutzte Spalte bestehen
    equipment_missing: str = db.Column(db.String(100), nullable=False, default="", server_default="")
    # Wochentage (0 = Mo ... 6 = So), an denen nach der Arbeit trainiert wird; Standard Di–Fr
    evening_training_days: str = db.Column(db.String(20), nullable=False, default="1,2,3,4", server_default="1,2,3,4")
    # Monate (1–12) auf der Rolle: lange Ausfahrten werden dann gekuerzt (docs/research/indoor-wintertraining.md)
    indoor_months: str = db.Column(
        db.String(40), nullable=False, default=DEFAULT_INDOOR_MONTHS, server_default=DEFAULT_INDOOR_MONTHS
    )
    # Zielgewicht in kg, falls als Gewicht (statt Ziel-Koerperfett) eingegeben; sonst None
    target_weight_kg: float | None = db.Column(db.Float, nullable=True)
    # Ruhetag der Standardwoche (0 = Mo ... 6 = So); Standard fuer neue Profile Dienstag
    rest_weekday: int = db.Column(db.Integer, nullable=False, default=1, server_default="1")
    # Geschlecht fuer den geschaetzten Grundumsatz ("m" | "f", engine.nutrition_calc.SEX_BMR_CONSTANT)
    sex: str = db.Column(db.String(1), nullable=False, default="m", server_default="m")
    # Ausdauersport ("cycling" | "running", engine.week_plan.SPORTS); running = nur erfassen, kein Radplan
    sport: str = db.Column(db.String(10), nullable=False, default="cycling", server_default="cycling")
    # Gemessene Basis-Tageswerte ohne Sport (Massnahmenplan, z. B. 2050 kcal / 107 / 198 / 83 / 43); alle vier
    # Hauptwerte gesetzt = Basiswerte-Modus (engine.day_timeline), sonst Formelberechnung (engine.nutrition_calc)
    base_kcal: float | None = db.Column(db.Float, nullable=True)
    base_protein_g: float | None = db.Column(db.Float, nullable=True)
    base_carbs_g: float | None = db.Column(db.Float, nullable=True)
    base_fat_g: float | None = db.Column(db.Float, nullable=True)
    base_fiber_g: float | None = db.Column(db.Float, nullable=True)
    # Defizit in kcal/Tag im Basiswerte-Modus (0/None = Erhaltung), mindert KH und Fett der Hauptmahlzeiten
    base_deficit_kcal: float | None = db.Column(db.Float, nullable=True)
    # Obergrenze kcal je Hauptmahlzeit im Basiswerte-Modus; Ueberschuss wird auf andere Mahlzeiten verteilt (None = kein Limit)
    max_meal_kcal: float | None = db.Column(db.Float, nullable=True, default=800.0, server_default="800")
    created_at: datetime = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: datetime = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
