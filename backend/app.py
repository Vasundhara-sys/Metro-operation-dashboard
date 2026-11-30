"""
Flask application factory for the Metro Station Anomaly Reporter backend.
"""

from pathlib import Path

from flask import Flask
from flask_cors import CORS

from config import Config
from database import db, init_db


def create_app(config_class=Config):
    """
    Create and configure the Flask application.

    Args:
        config_class: Configuration class to use (default: Config).

    Returns:
        Configured Flask app instance.
    """
    frontend_dir = Path(__file__).resolve().parent.parent / 'frontend' / 'dist'
    app = Flask(
        __name__,
        static_folder=str(frontend_dir),
        static_url_path='/frontend'
    )
    app.config['FRONTEND_SOURCE_DIR'] = str(frontend_dir.parent)
    app.config.from_object(config_class)

    # Enable CORS
    CORS(app)

    # Initialize database
    db.init_app(app)

    # Register blueprints
    from routes.main import main_bp
    from routes.auth import auth_bp
    from routes.analytics import analytics_bp
    from routes.validation import validation_bp
    from routes.classification import classification_bp
    from routes.notifications import notifications_bp
    from routes.handlers import handlers_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(validation_bp)
    app.register_blueprint(classification_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(handlers_bp)

    # Create tables and seed on first request via CLI
    @app.cli.command('init-db')
    def init_db_command():
        """Create database tables and seed initial data."""
        db.create_all()
        from seed_data import seed_database
        seed_database(db)
        print('Database initialized and seeded.')

    # Auto-create tables on startup
    with app.app_context():
        # Import models so they are registered
        import models  # noqa: F401
        db.create_all()
        from seed_data import seed_database
        seed_database(db)

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)
