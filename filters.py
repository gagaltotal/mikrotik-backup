"""Jinja2 template filters."""
from datetime import datetime


def fmt_dt(v):
    if not v:
        return '—'
    try:
        if isinstance(v, str):
            return datetime.fromisoformat(v.replace('Z', '+00:00')).strftime('%Y-%m-%d %H:%M:%S')
        return v.strftime('%Y-%m-%d %H:%M:%S')
    except Exception:
        return str(v)


def fmt_size(s):
    if not s:
        return '0 B'
    for u in ('B', 'KB', 'MB', 'GB'):
        if s < 1024:
            return f'{s:.1f} {u}'
        s /= 1024
    return f'{s:.1f} TB'


def status_class(s):
    return {
        'online':         'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300',
        'offline':        'bg-gray-100 text-gray-600 dark:bg-gray-700 dark:text-gray-300',
        'error':          'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-300',
        'backup_running': 'bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-blue-300 animate-pulse',
        'backup_success': 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300',
        'backup_failed':  'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-300',
        'success':        'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300',
        'failed':         'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-300',
    }.get(s, 'bg-gray-100 text-gray-600 dark:bg-gray-700 dark:text-gray-300')


def register_template_filters(app) -> None:
    app.add_template_filter(fmt_dt, 'fmt_dt')
    app.add_template_filter(fmt_size, 'fmt_size')
    app.add_template_filter(status_class, 'status_class')