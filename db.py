"""Backwards-compatible database module.

The ORM entities now live in the ``models`` package and the SQLAlchemy
instance in ``extensions``. This shim keeps legacy imports working:

    from db import db, User, Router, Backup, Schedule, ActivityLog, log_activity
"""
from extensions import db
from models import (ActivityLog, Backup, Router, Schedule, User,
                    log_activity)

__all__ = [
    'db',
    'User',
    'Router',
    'Backup',
    'Schedule',
    'ActivityLog',
    'log_activity',
]