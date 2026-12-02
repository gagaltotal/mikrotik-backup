"""
Flask extension singletons.

Kept in a dedicated module so models, services and controllers can import
them without creating circular imports through the application factory.
"""
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()