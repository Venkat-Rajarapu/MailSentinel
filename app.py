"""Main Flask application."""

from flask import Flask, render_template

from config import Config
from backend.routes.analysis_routes import analysis_bp
from backend.routes.history_routes import history_bp


def create_app(config_class=Config):

    app = Flask(
        __name__,
        template_folder="frontend/templates",
        static_folder="frontend/static"
    )

    app.config.from_object(config_class)

    # Register API blueprints
    app.register_blueprint(analysis_bp)
    app.register_blueprint(history_bp)

    # Main dashboard route
    @app.get("/")
    def index():

        return render_template("index.html")

    return app


if __name__ == "__main__":

    application = create_app()

    application.run(
        debug=application.config["DEBUG"]
    )