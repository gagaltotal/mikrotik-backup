"""Settings controller."""
import threading

from flask import (current_app, flash, redirect, render_template, request,
                   session, url_for)

from decorators import csrf_protect, login_required
from models import Router, User
from services import RouterService, UserService


class SettingsController:
    """Application settings (password change, bulk connection test)."""

    @staticmethod
    @login_required
    @csrf_protect
    def index():
        if request.method == 'POST':
            action = request.form.get('action')
            if action == 'change_password':
                cur = request.form.get('current_password', '')
                new = request.form.get('new_password', '')
                con = request.form.get('confirm_password', '')
                user = User.query.get(session['user_id'])
                ok, msg = UserService.change_password(user, cur, new, con)
                flash(msg, 'success' if ok else 'error')
            elif action == 'test_all':
                app = current_app._get_current_object()
                for r in Router.query.filter_by(enabled=True).all():
                    def _bg(rid=r.id):
                        with app.app_context():
                            RouterService.test_background(rid)
                    threading.Thread(target=_bg, daemon=True).start()
                flash('Testing all routers in background...', 'info')
            return redirect(url_for('settings'))
        return render_template('settings.html')