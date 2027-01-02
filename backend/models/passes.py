"""Zielpaesse und eigene Paesse; die feste Passliste liegt in data/passes.json."""

from datetime import datetime, timezone

from backend.extensions import db

CUSTOM_KEY_PREFIX = "eigen-"


class PassGoal(db.Model):
    """Ein Pass, den der Nutzer fahren will. pass_key verweist auf data/passes.json oder einen eigenen Pass."""

    __tablename__ = "pass_goals"

    pass_key: str = db.Column(db.String(80), primary_key=True)
    created_at: datetime = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)


class CustomPass(db.Model):
    """Vom Nutzer ergaenzter Pass, der nicht in der Passliste steht."""

    __tablename__ = "custom_passes"
    # ids nie wiederverwenden: Ziele (und spaeter Radtage) verweisen ueber den Schluessel auf den Pass
    __table_args__ = {"sqlite_autoincrement": True}

    id: int = db.Column(db.Integer, primary_key=True)
    name: str = db.Column(db.String(80), nullable=False)
    elevation_m: int = db.Column(db.Integer, nullable=False)
    region: str = db.Column(db.String(20), nullable=False)
    kind: str = db.Column(db.String(10), nullable=False, default="pass")

    @property
    def key(self) -> str:
        """Schluessel nach aussen, getrennt von den Schluesseln der Passliste."""
        return f"{CUSTOM_KEY_PREFIX}{self.id}"
