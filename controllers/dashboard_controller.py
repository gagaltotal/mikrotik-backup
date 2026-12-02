"""Dashboard controller."""
from datetime import datetime, time as dtime

from flask import render_template

from decorators import login_required
from models import ActivityLog, Backup, Router, Schedule


class DashboardController:
    """Overview page with aggregate statistics."""

    @staticmethod
    @login_required
    def index():
        routers = Router.query.order_by(Router.name).all()
        today_start = datetime.combine(datetime.utcnow().date(), dtime.min)
        stats = {
            'total': len(routers),
            'online': sum(1 for r in routers if r.last_status == 'online'),
            'backups': Backup.query.count(),
            'schedules': Schedule.query.filter_by(enabled=True).count(),
            'today': Backup.query.filter(Backup.created_at >= today_start).count(),
        }
        activity = (ActivityLog.query.order_by(ActivityLog.created_at.desc())
                    .limit(15).all())
        recent = (Backup.query.order_by(Backup.created_at.desc())
                  .limit(8).all())
        return render_template('dashboard.html', routers=routers,
                               stats=stats, activity=activity, recent=recent)