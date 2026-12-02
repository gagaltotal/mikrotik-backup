"""Application entry point / composition root.

Wires together config, extensions, models, services, controllers and routes.
Kept named ``app.py`` so ``FLASK_APP=app.py``, ``gunicorn app:app`` and
``from app import app, db, User`` keep working unchanged.

Architecture (MVC):
    routes.py        -> URL map
    controllers/     -> request handling (C in MVC)
    services/        -> business logic
    models/          -> SQLAlchemy entities (M in MVC)
    templates/       -> Jinja2 views (V in MVC)
"""
import os

from flask import Flask

import config
from cli import register_cli
from extensions import db, migrate
from filters import register_template_filters
from handlers import register_error_handlers
from logging_setup import setup_logging
from middleware import register_context_processors, register_security_headers
from models import (ActivityLog, Backup, Router, Schedule, User,
                    log_activity)
from routes import register_routes
from services import (BackupService, RouterService, ScheduleService,
                      UserService, status_hub)


# ── Backwards-compatible module-level helpers ────────────────────
def emit_status(router_id, status, message=''):
    """Legacy helper — emits an SSE status update."""
    status_hub.emit(router_id, status, message)


def perform_backup(router_id, backup_type_str, triggered_by='manual',
                   schedule_id=None):
    """Legacy helper — delegates to :class:`BackupService`."""
    return BackupService.perform(router_id, backup_type_str,
                                 triggered_by=triggered_by,
                                 schedule_id=schedule_id)


def _bg_test(rid):
    """Legacy helper — background connectivity test."""
    return RouterService.test_background(rid)


def _bootstrap_scheduler(app):
    import scheduler as sched
    sched.set_status_queue(status_hub.queue)
    sched.init_scheduler(app)
    sched.reload_all()


def create_app(config_object=config) -> Flask:
    """Application factory."""
    setup_logging()

    app = Flask(__name__)
    app.config.from_object(config_object)
    os.makedirs(config_object.BACKUP_DIR, exist_ok=True)

    # Extensions
    db.init_app(app)
    migrate.init_app(app, db)

    # Cross-cutting concerns
    register_context_processors(app)
    register_security_headers(app)
    register_template_filters(app)
    register_error_handlers(app)
    register_cli(app)

    # HTTP layer (routes -> controllers -> services -> models)
    register_routes(app)

    # Background scheduler
    _bootstrap_scheduler(app)

    return app


app = create_app()


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)