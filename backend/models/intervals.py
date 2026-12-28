"""Aus intervals.icu importierte Daten und Sync-Zustand."""

from datetime import date, datetime, timezone

from backend.engine.imported_training import ActivityRecord
from backend.extensions import db


class IcuActivity(db.Model):
    """Eine importierte Aktivitaet (Upsert nach icu_id)."""

    __tablename__ = "icu_activities"

    id: int = db.Column(db.Integer, primary_key=True)
    icu_id: str = db.Column(db.String(32), nullable=False, unique=True)
    day: date = db.Column(db.Date, nullable=False, index=True)
    type: str = db.Column(db.String(40), nullable=False)
    name: str | None = db.Column(db.String(200), nullable=True)
    moving_seconds: int | None = db.Column(db.Integer, nullable=True)
    joules: float | None = db.Column(db.Float, nullable=True)
    calories: float | None = db.Column(db.Float, nullable=True)
    training_load: float | None = db.Column(db.Float, nullable=True)
    avg_watts: float | None = db.Column(db.Float, nullable=True)
    weighted_watts: float | None = db.Column(db.Float, nullable=True)
    avg_hr: float | None = db.Column(db.Float, nullable=True)
    intensity: float | None = db.Column(db.Float, nullable=True)
    # lokal entfernt: Sync ueberschreibt die Zeile, laesst dieses Flag aber stehen
    ignored: bool = db.Column(db.Boolean, nullable=False, default=False, server_default="0")
    trainer: bool | None = db.Column(db.Boolean, nullable=True)
    decoupling: float | None = db.Column(db.Float, nullable=True)
    power_hr_z2: float | None = db.Column(db.Float, nullable=True)
    power_hr_z2_mins: int | None = db.Column(db.Integer, nullable=True)
    elevation_gain: float | None = db.Column(db.Float, nullable=True)
    zone_secs: list | None = db.Column(db.JSON(none_as_null=True), nullable=True)
    hr_zone_secs: list | None = db.Column(db.JSON(none_as_null=True), nullable=True)
    # per Nachimport geholt: zaehlt nur fuer Auswertungen, nicht fuer Kalender und kcal vergangener Tage
    history: bool = db.Column(db.Boolean, nullable=False, default=False, server_default="0")

    def to_record(self) -> ActivityRecord:
        """Sicht fuer die Engine."""
        return ActivityRecord(
            icu_id=self.icu_id,
            day=self.day,
            type=self.type,
            name=self.name,
            moving_seconds=self.moving_seconds,
            joules=self.joules,
            calories=self.calories,
            training_load=self.training_load,
            avg_watts=self.avg_watts,
            weighted_watts=self.weighted_watts,
            avg_hr=self.avg_hr,
            intensity=self.intensity,
            trainer=self.trainer,
            decoupling=self.decoupling,
            power_hr_z2=self.power_hr_z2,
            power_hr_z2_mins=self.power_hr_z2_mins,
            elevation_gain=self.elevation_gain,
            zone_secs=self.zone_secs,
            hr_zone_secs=self.hr_zone_secs,
        )


class IcuWellness(db.Model):
    """Wellness-Werte eines Tages; checkin_id verweist auf den daraus erzeugten Auto-Check-in."""

    __tablename__ = "icu_wellness"

    id: int = db.Column(db.Integer, primary_key=True)
    day: date = db.Column(db.Date, nullable=False, unique=True)
    resting_hr: float | None = db.Column(db.Float, nullable=True)
    hrv: float | None = db.Column(db.Float, nullable=True)
    weight_kg: float | None = db.Column(db.Float, nullable=True)
    body_fat_pct: float | None = db.Column(db.Float, nullable=True)
    sleep_secs: int | None = db.Column(db.Integer, nullable=True)
    sleep_score: float | None = db.Column(db.Float, nullable=True)
    checkin_id: int | None = db.Column(db.Integer, db.ForeignKey("checkins.id"), nullable=True)
    ctl: float | None = db.Column(db.Float, nullable=True)  # Fitness
    atl: float | None = db.Column(db.Float, nullable=True)  # Ermuedung


class IntegrationState(db.Model):
    """Schluessel/Wert fuer den Sync-Zustand (last_sync, last_error)."""

    __tablename__ = "integration_state"

    id: int = db.Column(db.Integer, primary_key=True)
    key: str = db.Column(db.String(64), nullable=False, unique=True)
    value: str | None = db.Column(db.String(500), nullable=True)
    updated_at: datetime = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


def imported_records(day_from: date, day_to: date) -> dict[date, list[ActivityRecord]]:
    """Importierte Aktivitaeten im Zeitraum, nach Tag gruppiert (ohne Nachimport, ohne ausgeblendete)."""
    result: dict[date, list[ActivityRecord]] = {}
    rows = IcuActivity.query.filter(
        IcuActivity.day >= day_from, IcuActivity.day <= day_to, IcuActivity.ignored.is_(False),
        IcuActivity.history.is_(False),
    ).all()
    for row in rows:
        result.setdefault(row.day, []).append(row.to_record())
    return result


class IcuRideDetail(db.Model):
    """Verdichtete Verlaufsdaten einer Fahrt, beim ersten Oeffnen geholt."""

    __tablename__ = "icu_ride_details"

    icu_id: str = db.Column(db.String(32), primary_key=True)
    fetched_at: datetime = db.Column(db.DateTime, nullable=False)
    data: dict = db.Column(db.JSON, nullable=False)
