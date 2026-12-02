from datetime import datetime

from extensions import db


class ActivityLog(db.Model):
    __tablename__ = 'activity_log'

    id = db.Column(db.Integer, primary_key=True)
    router_id = db.Column(db.Integer, db.ForeignKey('routers.id', ondelete='SET NULL'))
    action = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(50), nullable=False)
    message = db.Column(db.String(500))
    details = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    router = db.relationship('Router', backref='activity_logs')

    @property
    def router_name(self):
        return self.router.name if self.router else 'System'

    @classmethod
    def log(cls, router_id, action, status, message='', details=''):
        entry = cls(
            router_id=router_id, action=action, status=status,
            message=message, details=details,
        )
        db.session.add(entry)
        db.session.commit()
        return entry


def log_activity(router_id, action, status, message='', details=''):
    """Backwards-compatible functional wrapper around ``ActivityLog.log``."""
    return ActivityLog.log(router_id, action, status, message, details)