"""Route layer — maps URLs to controller actions.

Endpoint names are kept identical to the previous monolithic ``app.py`` so
every existing ``url_for(...)`` call in the templates keeps working.
"""
from controllers import (AuthController, BackupController,
                         DashboardController, EventController,
                         RouterController, ScheduleController,
                         SettingsController)


def register_routes(app) -> None:
    # ── Auth ────────────────────────────────────────────────────
    app.add_url_rule('/login', 'login', AuthController.login,
                     methods=['GET', 'POST'])
    app.add_url_rule('/logout', 'logout', AuthController.logout)

    # ── Dashboard ───────────────────────────────────────────────
    app.add_url_rule('/', 'dashboard', DashboardController.index)

    # ── Routers ─────────────────────────────────────────────────
    app.add_url_rule('/routers', 'routers', RouterController.index)
    app.add_url_rule('/routers/new', 'router_new',
                     RouterController.new, methods=['GET', 'POST'])
    app.add_url_rule('/routers/<int:rid>/edit', 'router_edit',
                     RouterController.edit, methods=['GET', 'POST'])
    app.add_url_rule('/routers/<int:rid>/delete', 'router_delete',
                     RouterController.delete, methods=['POST'])

    # ── Router / backup APIs ────────────────────────────────────
    app.add_url_rule('/api/routers/test', 'api_test_inline',
                     RouterController.api_test_inline, methods=['POST'])
    app.add_url_rule('/api/routers/<int:rid>/test', 'api_test_saved',
                     RouterController.api_test_saved, methods=['POST'])
    app.add_url_rule('/api/routers/<int:rid>/backup', 'api_trigger_backup',
                     BackupController.api_trigger, methods=['POST'])

    # ── Schedules ───────────────────────────────────────────────
    app.add_url_rule('/schedules', 'schedules', ScheduleController.index)
    app.add_url_rule('/schedules/new', 'schedule_new',
                     ScheduleController.new, methods=['POST'])
    app.add_url_rule('/schedules/<int:sid>/delete', 'schedule_delete',
                     ScheduleController.delete, methods=['POST'])
    app.add_url_rule('/api/schedules/<int:sid>/toggle', 'schedule_toggle',
                     ScheduleController.toggle, methods=['POST'])

    # ── History / backups ───────────────────────────────────────
    app.add_url_rule('/history', 'history', BackupController.history)
    app.add_url_rule('/backups/<int:bid>/download', 'backup_download',
                     BackupController.download)
    app.add_url_rule('/backups/<int:bid>/delete', 'backup_delete',
                     BackupController.delete, methods=['POST'])

    # ── Settings ────────────────────────────────────────────────
    app.add_url_rule('/settings', 'settings', SettingsController.index,
                     methods=['GET', 'POST'])

    # ── Events / health ─────────────────────────────────────────
    app.add_url_rule('/api/events', 'sse_events', EventController.sse_events)
    app.add_url_rule('/api/routers/status', 'api_routers_status',
                     EventController.routers_status)
    app.add_url_rule('/health', 'health', EventController.health)