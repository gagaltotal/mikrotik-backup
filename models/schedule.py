from datetime import datetime

from extensions import db


class Schedule(db.Model):
    __tablename__ = 'schedules'

    id = db.Column(db.Integer, primary_key=True)
    router_id = db.Column(db.Integer, db.ForeignKey('routers.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    backup_type = db.Column(db.String(20), nullable=False)
    cron_expr = db.Column(db.String(100), nullable=False)
    enabled = db.Column(db.Boolean, default=True)
    keep_count = db.Column(db.Integer, default=10)
    last_run = db.Column(db.DateTime)
    next_run = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def router_name(self):
        return self.router.name if self.router else None

    @property
    def router_host(self):
        return self.router.host if self.router else None