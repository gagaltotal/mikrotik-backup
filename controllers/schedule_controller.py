"""Schedule controller."""
from flask import flash, jsonify, redirect, render_template, request, url_for

from decorators import csrf_protect, login_required
from models import Router, Schedule
from services import ScheduleService


class ScheduleController:
    """CRUD + toggle for backup schedules."""

    @staticmethod
    @login_required
    def index():
        rows = Schedule.query.order_by(Schedule.name).all()
        routers = (Router.query.filter_by(enabled=True)
                   .order_by(Router.name).all())
        return render_template('schedules.html', schedules=rows, routers=routers)

    @staticmethod
    @login_required
    @csrf_protect
    def new():
        errors = ScheduleService.validate(request.form)
        if errors:
            for e in errors:
                flash(e, 'error')
            return redirect(url_for('schedules'))

        name = (request.form.get('name') or '').strip()
        ScheduleService.create(request.form)
        flash(f'Schedule "{name}" created.', 'success')
        return redirect(url_for('schedules'))

    @staticmethod
    @login_required
    @csrf_protect
    def delete(sid):
        s = Schedule.query.get_or_404(sid)
        name = ScheduleService.delete(s)
        flash(f'Schedule "{name}" deleted.', 'success')
        return redirect(url_for('schedules'))

    @staticmethod
    @login_required
    @csrf_protect
    def toggle(sid):
        s = Schedule.query.get_or_404(sid)
        ScheduleService.toggle(s)
        return jsonify({'success': True, 'enabled': s.enabled})