"""Backup orchestration service."""
import json
import logging
import os
from datetime import datetime

import config
from extensions import db
from mikrotik import BackupType, MikrotikClient
from models import Backup, Router, Schedule
from models.activity_log import log_activity
from security import decrypt_password, is_safe_path, safe_join_path, sanitize_filename
from services.events import status_hub

logger = logging.getLogger('mikrotik_backup')


class BackupService:
    """Creates, stores and prunes MikroTik backups."""

    @staticmethod
    def perform(router_id, backup_type_str, triggered_by='manual', schedule_id=None):
        router = Router.query.get(router_id)
        if not router:
            return None
        if backup_type_str not in ('full', 'config'):
            return None

        btype = BackupType.FULL if backup_type_str == 'full' else BackupType.CONFIG
        status_hub.emit(router_id, 'backup_running', f'Starting {backup_type_str} backup...')
        safe_name = sanitize_filename(router.name)
        date_str = datetime.now().strftime('%Y-%m-%d')

        try:
            bdir = safe_join_path(config.BACKUP_DIR, safe_name, date_str)
        except ValueError:
            logger.error(f'Path error for router {router_id}')
            return None
        os.makedirs(bdir, exist_ok=True)

        pwd = decrypt_password(router.password_enc) if router.password_enc else ''
        key = decrypt_password(router.ssh_key_enc) if router.ssh_key_enc else ''
        client = None
        try:
            client = MikrotikClient(host=router.host, port=router.port,
                                    username=router.username, password=pwd,
                                    ssh_key=key, timeout=30)
            client.connect()
            status_hub.emit(router_id, 'backup_running', 'Creating backup on router...')
            remote_name = client.create_backup(btype, safe_name)
            status_hub.emit(router_id, 'backup_running', 'Downloading file...')
            local_name = sanitize_filename(remote_name)
            local_path = safe_join_path(bdir, local_name)
            client.download_file(remote_name, local_path)
            fsize = os.path.getsize(local_path)
            client.delete_file(remote_name)
            rel = os.path.relpath(local_path, config.BACKUP_DIR)

            backup = Backup(router_id=router_id, backup_type=backup_type_str,
                            filename=local_name, file_path=rel, file_size=fsize,
                            status='success', triggered_by=triggered_by)
            db.session.add(backup)
            router.last_status = 'online'
            router.last_seen = datetime.utcnow()
            db.session.commit()

            log_activity(router_id, 'backup', 'success',
                         f'{backup_type_str} ({fsize} bytes)',
                         json.dumps({'backup_id': backup.id}))
            status_hub.emit(router_id, 'backup_success', f'Completed: {local_name}')

            if schedule_id:
                BackupService.apply_retention(router_id, schedule_id)
                sched_obj = Schedule.query.get(schedule_id)
                if sched_obj:
                    sched_obj.last_run = datetime.utcnow()
                    db.session.commit()
                    import scheduler as sched
                    sched.reload_all()
            return backup.id
        except Exception as exc:
            msg = str(exc)
            backup = Backup(router_id=router_id, backup_type=backup_type_str,
                            status='failed', error_message=msg,
                            triggered_by=triggered_by)
            db.session.add(backup)
            router.last_status = 'error'
            db.session.commit()
            log_activity(router_id, 'backup', 'failed', msg)
            status_hub.emit(router_id, 'backup_failed', msg)
            logger.exception(f'Backup failed for router {router_id}')
            return None
        finally:
            if client:
                client.close()

    @staticmethod
    def apply_retention(router_id, schedule_id):
        s = Schedule.query.get(schedule_id)
        if not s or not s.keep_count:
            return
        keep = s.keep_count
        bk = (Backup.query.filter_by(router_id=router_id, status='success')
              .order_by(Backup.created_at.desc()).all())
        if len(bk) <= keep:
            return
        for b in bk[keep:]:
            fp = os.path.join(config.BACKUP_DIR, b.file_path)
            if is_safe_path(config.BACKUP_DIR, fp) and os.path.exists(fp):
                try:
                    os.remove(fp)
                except OSError as e:
                    logger.warning(f'rm {fp}: {e}')
            db.session.delete(b)
        db.session.commit()

    @staticmethod
    def delete_file(backup) -> None:
        if not backup.file_path:
            return
        fp = os.path.join(config.BACKUP_DIR, backup.file_path)
        if is_safe_path(config.BACKUP_DIR, fp) and os.path.exists(fp):
            try:
                os.remove(fp)
            except OSError as e:
                logger.warning(f'rm {fp}: {e}')

    @staticmethod
    def delete_record(backup) -> None:
        """Delete a backup row and write an activity log entry."""
        router_id = backup.router_id
        filename = backup.filename
        db.session.delete(backup)
        db.session.commit()
        log_activity(router_id, 'backup_deleted', 'success',
                     f'Removed {filename}')