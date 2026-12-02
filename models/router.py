from datetime import datetime

from extensions import db


class Router(db.Model):
    __tablename__ = 'routers'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    host = db.Column(db.String(253), nullable=False)
    port = db.Column(db.Integer, nullable=False, default=22)
    username = db.Column(db.String(50), nullable=False)
    password_enc = db.Column(db.LargeBinary)
    ssh_key_enc = db.Column(db.LargeBinary)
    auth_method = db.Column(db.String(20), default='password')
    enabled = db.Column(db.Boolean, default=True)
    tags = db.Column(db.String(200))
    notes = db.Column(db.Text)
    last_seen = db.Column(db.DateTime)
    last_status = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    backups = db.relationship('Backup', backref='router', cascade='all, delete-orphan')
    schedules = db.relationship('Schedule', backref='router', cascade='all, delete-orphan')

    @property
    def router_name(self):
        return self.name