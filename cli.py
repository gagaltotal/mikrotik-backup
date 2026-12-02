"""Custom Flask CLI commands."""
import click
from werkzeug.security import generate_password_hash

from extensions import db
from models import User


def register_cli(app) -> None:
    @app.cli.command('create-admin')
    @click.argument('username')
    @click.argument('password')
    def create_admin(username, password):
        """Creates an initial admin user."""
        with app.app_context():
            if User.query.filter_by(username=username).first():
                print('User already exists.')
                return
            user = User(username=username,
                        password_hash=generate_password_hash(password))
            db.session.add(user)
            db.session.commit()
            print(f"Admin user '{username}' created successfully.")