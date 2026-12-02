"""Authentication controller."""
import time

from flask import (current_app, flash, redirect, render_template, request,
                   session, url_for)

import config
from decorators import login_required
from security import validate_csrf_token
from services import CaptchaService, UserService


class AuthController:
    """Login, logout and rate limiting."""

    @staticmethod
    def _attempts() -> dict:
        if not hasattr(current_app, '_attempts'):
            current_app._attempts = {}
        return current_app._attempts

    @staticmethod
    def _render_login():
        """Render the login page with a fresh math captcha challenge."""
        return render_template('login.html',
                               captcha_question=CaptchaService.generate())

    @staticmethod
    def login():
        if 'user_id' in session:
            return redirect(url_for('dashboard'))

        if request.method == 'POST':
            if not validate_csrf_token(request.form.get('csrf_token')):
                flash('Session expired. Please retry.', 'error')
                return AuthController._render_login()

            ip = request.remote_addr or 'unknown'
            key = f'_lr:{ip}'
            attempts = AuthController._attempts()

            now = time.time()
            arr = [t for t in attempts.get(key, [])
                   if now - t < config.LOGIN_WINDOW_SECONDS]

            if len(arr) >= config.LOGIN_MAX_ATTEMPTS:
                flash('Too many attempts. Wait 5 minutes.', 'error')
                return AuthController._render_login()

            # Math captcha is verified server-side; a wrong answer blocks the
            # login before the username/password pair is even evaluated.
            if not CaptchaService.verify(request.form.get('captcha_answer')):
                flash('Captcha answer is incorrect. Please try again.', 'error')
                return AuthController._render_login()

            username = (request.form.get('username') or '').strip()[:100]
            password = request.form.get('password') or ''

            user = UserService.verify_credentials(username, password)

            if user:
                session.clear()
                session['user_id'] = user.id
                session['username'] = user.username
                session.permanent = True

                UserService.record_login(user)

                attempts.pop(key, None)

                nxt = request.args.get('next') or url_for('dashboard')

                if not nxt.startswith('/') or nxt.startswith('//'):
                    nxt = url_for('dashboard')

                return redirect(nxt)

            arr.append(now)
            attempts[key] = arr
            flash('Invalid username or password.', 'error')

        return AuthController._render_login()

    @staticmethod
    @login_required
    def logout():
        session.clear()
        return redirect(url_for('login'))