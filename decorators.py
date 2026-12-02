"""Reusable view decorators."""
from functools import wraps

from flask import abort, jsonify, redirect, request, session, url_for

from security import validate_csrf_token


def login_required(f):
    """Require an authenticated session (JSON aware)."""
    @wraps(f)
    def _w(*a, **kw):
        if 'user_id' not in session:
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Unauthorized'}), 401
            return redirect(url_for('login', next=request.url))
        return f(*a, **kw)
    return _w


def csrf_protect(f):
    """Validate the CSRF token on state-changing requests."""
    @wraps(f)
    def _w(*a, **kw):
        if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            tok = (request.headers.get('X-CSRF-Token')
                   or request.form.get('csrf_token')
                   or (request.get_json(silent=True) or {}).get('csrf_token'))
            if not validate_csrf_token(tok):
                abort(403, 'Invalid CSRF token')
        return f(*a, **kw)
    return _w