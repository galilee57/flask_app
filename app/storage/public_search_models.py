"""Persistent admission control and alert delivery for public search."""
from app.extensions import db


class PublicSearchState(db.Model):
    __tablename__ = "public_search_state"

    id = db.Column(db.Integer, primary_key=True)
    enabled = db.Column(db.Boolean, nullable=False, default=False)
    day = db.Column(db.Integer, nullable=False, default=0)
    admitted = db.Column(db.Integer, nullable=False, default=0)
    refused = db.Column(db.Integer, nullable=False, default=0)
    alerts = db.Column(db.Integer, nullable=False, default=0)


class PublicSearchIP(db.Model):
    __tablename__ = "public_search_ip"

    address = db.Column(db.String(45), primary_key=True)
    blocked = db.Column(db.Boolean, nullable=False, default=False)
    updated_at = db.Column(db.BigInteger, nullable=False, default=0, index=True)
    period_started = db.Column(db.BigInteger, nullable=False, default=0)
    minute = db.Column(db.Integer, nullable=False, default=0)
    minute_admitted = db.Column(db.Integer, nullable=False, default=0)
    day = db.Column(db.Integer, nullable=False, default=0)
    day_admitted = db.Column(db.Integer, nullable=False, default=0)
    admitted = db.Column(db.Integer, nullable=False, default=0)
    refused = db.Column(db.Integer, nullable=False, default=0)
    first_refusal = db.Column(db.BigInteger)
    recent_refusals = db.Column(db.JSON, nullable=False, default=list)
    alert_at = db.Column(db.BigInteger, nullable=False, default=0)


class PublicSearchAlert(db.Model):
    __tablename__ = "public_search_alert"

    id = db.Column(db.String(32), primary_key=True)
    created_at = db.Column(db.BigInteger, nullable=False, index=True)
    attempt_at = db.Column(db.BigInteger, nullable=False, default=0)
    attempts = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(12), nullable=False, default="pending")
