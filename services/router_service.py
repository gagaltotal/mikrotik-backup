"""Router management service."""
import logging
from datetime import datetime

from extensions import db
from mikrotik import MikrotikClient
from models import Router
from models.activity_log import log_activity
from security import (decrypt_password, encrypt_password, validate_hostname,
                      validate_port)
from services.events import status_hub

logger = logging.getLogger('mikrotik_backup')


class RouterService:
    """Validation, persistence and connectivity checks for routers."""

    # ── validation ───────────────────────────────────────────────
    @staticmethod
    def validate_form(form, is_edit=False):
        errors = []
        name = (form.get('name') or '').strip()
        host = (form.get('host') or '').strip()
        port = validate_port(form.get('port', 22))
        username = (form.get('username') or '').strip()
        auth_method = form.get('auth_method', 'password')
        password = form.get('password', '')
        ssh_key = form.get('ssh_key', '')
        if not name or len(name) > 100:
            errors.append('Name is required (max 100 chars).')
        if not host or not validate_hostname(host):
            errors.append('A valid IP address or hostname is required.')
        if port is None:
            errors.append('Port must be 1–65535.')
        if not username or len(username) > 50:
            errors.append('Username is required (max 50 chars).')
        if auth_method == 'password' and not password and not is_edit:
            errors.append('Password is required.')
        if auth_method == 'key' and not ssh_key and not is_edit:
            errors.append('SSH private key is required.')
        if len(form.get('notes', '') or '') > 2000:
            errors.append('Notes too long (max 2000 chars).')
        return errors

    # ── persistence ──────────────────────────────────────────────
    @staticmethod
    def insert(form):
        router = Router(
            name=form.get('name').strip(),
            host=form.get('host').strip(),
            port=validate_port(form.get('port', 22)) or 22,
            username=form.get('username').strip(),
            auth_method=form.get('auth_method', 'password'),
            enabled=bool(form.get('enabled')),
            tags=(form.get('tags') or '').strip()[:200],
            notes=(form.get('notes') or '').strip()[:2000],
        )
        password = form.get('password', '')
        ssh_key = form.get('ssh_key', '')
        if password:
            router.password_enc = encrypt_password(password)
        if ssh_key:
            router.ssh_key_enc = encrypt_password(ssh_key)
        db.session.add(router)
        db.session.commit()
        log_activity(router.id, 'router_created', 'success', f'"{router.name}" added')
        return router

    @staticmethod
    def update(router, form):
        router.name = form.get('name').strip()
        router.host = form.get('host').strip()
        router.port = validate_port(form.get('port', 22)) or 22
        router.username = form.get('username').strip()
        router.auth_method = form.get('auth_method', 'password')
        router.enabled = bool(form.get('enabled'))
        router.tags = (form.get('tags') or '').strip()[:200]
        router.notes = (form.get('notes') or '').strip()[:2000]

        password = form.get('password', '')
        ssh_key = form.get('ssh_key', '')
        if password:
            router.password_enc = encrypt_password(password)
        if ssh_key:
            router.ssh_key_enc = encrypt_password(ssh_key)
        db.session.commit()
        log_activity(router.id, 'router_updated', 'success', f'"{router.name}" updated')
        return router

    @staticmethod
    def delete(router):
        import scheduler as sched
        from models import Schedule
        for s in Schedule.query.filter_by(router_id=router.id).all():
            sched.remove_schedule_job(s.id)
        name = router.name
        rid = router.id
        db.session.delete(router)
        db.session.commit()
        log_activity(rid, 'router_deleted', 'success', f'"{name}" removed')
        return name

    # ── connectivity ─────────────────────────────────────────────
    @staticmethod
    def test_inline(data):
        host = (data.get('host') or '').strip()
        port = validate_port(data.get('port', 22)) or 22
        username = (data.get('username') or '').strip()
        password = data.get('password', '')
        auth_method = data.get('auth_method', 'password')
        ssh_key = data.get('ssh_key', '')
        if not validate_hostname(host):
            return {'success': False, 'message': 'Invalid host.'}
        if not username:
            return {'success': False, 'message': 'Username required.'}
        try:
            c = MikrotikClient(
                host=host, port=port, username=username,
                password=password if auth_method == 'password' else None,
                ssh_key=ssh_key if auth_method == 'key' else None,
                timeout=12,
            )
            ok, info = c.test_connection()
            return {'success': ok, 'message': 'OK' if ok else str(info),
                    'info': info if ok else None}
        except Exception:
            logger.exception('Inline router test failed')
            return {'success': False, 'message': 'Connection failed.'}

    @staticmethod
    def test_saved(router):
        pwd = decrypt_password(router.password_enc) if router.password_enc else ''
        key = decrypt_password(router.ssh_key_enc) if router.ssh_key_enc else ''
        try:
            c = MikrotikClient(host=router.host, port=router.port,
                               username=router.username, password=pwd,
                               ssh_key=key, timeout=12)
            ok, info = c.test_connection()
            router.last_status = 'online' if ok else 'offline'
            if ok:
                router.last_seen = datetime.utcnow()
            db.session.commit()
            log_activity(router.id, 'connection_test',
                         'success' if ok else 'failed',
                         'OK' if ok else str(info))
            status_hub.emit(router.id, router.last_status,
                            'Connection OK' if ok else str(info))
            return {'success': ok, 'message': str(info) if not ok else 'OK',
                    'info': info if ok else None}
        except Exception:
            router.last_status = 'error'
            db.session.commit()
            logger.exception('Saved router test failed')
            return {'success': False, 'message': 'Connection failed.'}

    @staticmethod
    def test_background(router_id):
        router = Router.query.get(router_id)
        if not router:
            return
        pwd = decrypt_password(router.password_enc) if router.password_enc else ''
        key = decrypt_password(router.ssh_key_enc) if router.ssh_key_enc else ''
        try:
            c = MikrotikClient(host=router.host, port=router.port,
                               username=router.username, password=pwd,
                               ssh_key=key, timeout=10)
            ok, _ = c.test_connection()
            router.last_status = 'online' if ok else 'offline'
            if ok:
                router.last_seen = datetime.utcnow()
            db.session.commit()
            status_hub.emit(router.id, router.last_status,
                            'OK' if ok else 'Connection failed')
        except Exception as exc:
            router.last_status = 'error'
            db.session.commit()
            status_hub.emit(router.id, 'error', str(exc))