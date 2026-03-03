from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
import os
from dotenv import load_dotenv

load_dotenv()

# shared database instance
db = SQLAlchemy()


def create_app(test_config=None):
    """Application factory.

    :param test_config: optional dict of configuration overrides (used by tests)
    """
    app = Flask(__name__, instance_relative_config=False)

    # default configuration
    app.config.from_mapping(
        SQLALCHEMY_DATABASE_URI='sqlite:///arcolab.db',
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        # API key for HTTP authentication
        API_KEY=os.getenv('API_KEY', 'test-api-key-12345'),
        # Email configuration
        MAIL_SERVER=os.getenv('MAIL_SERVER', 'smtp.gmail.com'),
        MAIL_PORT=int(os.getenv('MAIL_PORT', 587)),
        MAIL_USE_TLS=os.getenv('MAIL_USE_TLS', True),
        MAIL_USERNAME=os.getenv('MAIL_USERNAME', ''),
        MAIL_PASSWORD=os.getenv('MAIL_PASSWORD', ''),
        # Notification settings
        ENABLE_EMAIL_NOTIFICATIONS=os.getenv('ENABLE_EMAIL_NOTIFICATIONS', 'false').lower() == 'true',
        ENABLE_SMS_NOTIFICATIONS=os.getenv('ENABLE_SMS_NOTIFICATIONS', 'false').lower() == 'true',
    )

    if test_config is not None:
        app.config.update(test_config)

    # initialize extensions
    db.init_app(app)
    # allow CORS for all endpoints (dashboard and API)
    CORS(app, resources={r"/*": {"origins": "*"}})

    # create database tables
    with app.app_context():
        db.create_all()

    # register blueprints
    from . import routes
    from .admin_routes import admin_bp
    from .reporting_routes import reporting_bp
    from .shift_routes import shift_bp

    # The main blueprint handles both the API endpoints and the dashboard
    # without any global prefix so that `/` and `/dashboard` remain reachable.
    app.register_blueprint(routes.bp)

    # Admin, reporting and shift routes still use their own prefixes.
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(reporting_bp, url_prefix='/reports')
    app.register_blueprint(shift_bp, url_prefix='/shifts')

    return app

