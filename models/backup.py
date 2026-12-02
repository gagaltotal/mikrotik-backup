from datetime import datetime

from extensions import db


class Backup(db.Model):
    __tablename__ = 'backups'

    id = db.Column(db.Integer, primary_key=True)
    router_id = db.Column(db.Integer, db.ForeignKey('routers.id', ondelete='CASCADE'), nullable=False)
    backup_type = db.Column(db.String(20), nullable=False)
    filename = db.Column(db.String(255), default='')
    file_path = db.Column(db.String(500), default='')
    file_size = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), nullable=False)
    error_message = db.Column(db.Text)
    triggered_by = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def router_name(self):
        return self.router.name if self.router else None