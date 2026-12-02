"""Backup controller (history, download, delete, manual trigger)."""
import os
import threading

from flask import (abort, current_app, flash, jsonify, redirect,
                   render_template, request, send_file, session, url_for)

import config
from decorators import csrf_protect, login_required
from models import ActivityLog, Backup, Router
from models.activity_log import log_activity
from security import is_safe_path
from services import BackupService


class BackupController:
    """Backup records and manual backup execution."""

    @staticmethod
    @login_required
    def history():
        page = max(1, request.args.get('page', 1, type=int))
        per_page = 50
        rf = request.args.get('router', '', type=str)
        sf = request.args.get('status', '', type=str)

        q = Backup.query
        if rf:
            q = q.filter_by(router_id=rf)
        if sf:
            q = q.filter_by(status=sf)

        pagination = q.order_by(Backup.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False)
        activity = (ActivityLog.query.order_by(ActivityLog.created_at.desc())
                    .limit(100).all())
        routers = Router.query.order_by(Router.name).all()

        return render_template('history.html', backups=pagination.items,
                               activity=activity, routers=routers, page=page,
                               per_page=per_page, total=pagination.total,
                               rf=rf, sf=sf)

    @staticmethod
    @login_required
    def download(bid):
        b = Backup.query.get_or_404(bid)
        if b.status != 'success':
            abort(404)
        fp = os.path.join(config.BACKUP_DIR, b.file_path)
        if not is_safe_path(config.BACKUP_DIR, fp):
            abort(403)
        if not os.path.isfile(fp):
            abort(404)
        log_activity(b.router_id, 'backup_download', 'success',
                     f'Downloaded {b.filename}')
        return send_file(fp, as_attachment=True, download_name=b.filename)

    @staticmethod
    @login_required
    @csrf_protect
    def delete(bid):
        b = Backup.query.get_or_404(bid)
        BackupService.delete_file(b)
        BackupService.delete_record(b)
        flash('Backup deleted.', 'success')
        return redirect(url_for('history'))

    @staticmethod
    @login_required
    @csrf_protect
    def api_trigger(rid):
        Router.query.get_or_404(rid)
        data = request.get_json(silent=True) or {}
        btype = data.get('backup_type', 'full')
        if btype not in ('full', 'config'):
            return jsonify({'success': False, 'message': 'Invalid type'}), 400

        user = session.get('username', 'unknown')
        app = current_app._get_current_object()

        def _bg():
            with app.app_context():
                BackupService.perform(rid, btype, triggered_by=f'manual:{user}')

        threading.Thread(target=_bg, daemon=True).start()
        return jsonify({'success': True,
                        'message': f'{btype} backup started'})

