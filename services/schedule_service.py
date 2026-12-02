"""Schedule management service."""
from extensions import db
from models import Router, Schedule
from models.activity_log import log_activity


class ScheduleService:
    """CRUD + validation for backup schedules."""

    @staticmethod
    def validate(form):
        name = (form.get('name') or '').strip()
        router_id = form.get('router_id', type=int)
        backup_type = form.get('backup_type', 'full')
        cron_expr = (form.get('cron_expr') or '').strip()
        keep_count = form.get('keep_count', 10, type=int)

        errors = []
        if not name or len(name) > 100:
            errors.append('Name is required (max 100 chars).')
        if not router_id:
            errors.append('Router is required.')
        if backup_type not in ('full', 'config'):
            errors.append('Invalid backup type.')
        if not cron_expr:
            errors.append('Cron expression is required.')
        else:
            try:
                from apscheduler.triggers.cron import CronTrigger
                CronTrigger.from_crontab(cron_expr)
            except Exception:
                errors.append(f'Invalid cron expression: {cron_expr}')
        if not (1 <= (keep_count or 10) <= 1000):
            errors.append('Keep count must be 1–1000.')
        if router_id and not Router.query.get(router_id):
            errors.append('Router not found.')
        return errors

    @staticmethod
    def create(form):
        import scheduler as sched
        name = (form.get('name') or '').strip()
        router_id = form.get('router_id', type=int)
        backup_type = form.get('backup_type', 'full')
        cron_expr = (form.get('cron_expr') or '').strip()
        enabled = bool(form.get('enabled'))
        keep_count = form.get('keep_count', 10, type=int)

        s = Schedule(router_id=router_id, name=name, backup_type=backup_type,
                     cron_expr=cron_expr, enabled=enabled, keep_count=keep_count)
        db.session.add(s)
        db.session.commit()

        if enabled:
            sched.add_schedule_job(s)
        log_activity(router_id, 'schedule_created', 'success', f'"{name}"')
        return s

    @staticmethod
    def delete(schedule):
        import scheduler as sched
        sched.remove_schedule_job(schedule.id)
        name = schedule.name
        router_id = schedule.router_id
        db.session.delete(schedule)
        db.session.commit()
        log_activity(router_id, 'schedule_deleted', 'success', f'"{name}"')
        return name

    @staticmethod
    def toggle(schedule):
        import scheduler as sched
        schedule.enabled = not schedule.enabled
        db.session.commit()
        if schedule.enabled:
            sched.add_schedule_job(schedule)
        else:
            sched.remove_schedule_job(schedule.id)
        return schedule