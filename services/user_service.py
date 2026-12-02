"""User / authentication service."""
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db
from models import User


class UserService:
    """Authentication and account management helpers."""

    @staticmethod
    def get_by_username(username):
        return User.query.filter_by(username=username).first()

    @staticmethod
    def ensure_admin(username, password):
        if User.query.filter_by(username=username).first():
            return None
        user = User(username=username, password_hash=generate_password_hash(password))
        db.session.add(user)
        db.session.commit()
        return user

    @staticmethod
    def verify_credentials(username, password):
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, password):
            return user
        return None

    @staticmethod
    def record_login(user):
        from datetime import datetime
        user.last_login = datetime.utcnow()
        db.session.commit()

    @staticmethod
    def change_password(user, current, new, confirm):
        """Return (ok, message)."""
        if not user or not check_password_hash(user.password_hash, current):
            return False, 'Current password incorrect.'
        if len(new) < 8:
            return False, 'New password must be ≥ 8 characters.'
        if new != confirm:
            return False, 'Passwords do not match.'
        user.password_hash = generate_password_hash(new)
        db.session.commit()
        return True, 'Password changed.'