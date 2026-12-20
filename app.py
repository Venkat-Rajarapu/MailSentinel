"""Main Flask application."""

from flask import Flask, render_template

from config import Config
from backend.routes.analysis_routes import analysis_bp
from backend.routes.history_routes import history_bp
from backend.database.db import initialize_database


def create_app(config_class=Config):
    """Create and configure the Flask application."""

    app = Flask(
        __name__,
        template_folder="frontend/templates",
        static_folder="frontend/static"
    )

    app.config.from_object(config_class)

    # Register API blueprints
    app.register_blueprint(analysis_bp)
    app.register_blueprint(history_bp)

    # Initialize database tables
    initialize_database()

    # Main dashboard route
    @app.get("/")
    def index():
        return render_template("index.html")

    return app


# Create Flask application instance for Gunicorn and Render
application = create_app()


if __name__ == "__main__":
    application.run(
        debug=application.config["DEBUG"]
    )