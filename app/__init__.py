
from flask import Flask
from flask_migrate import Migrate

from app.database import db
from app.routes.person_routes import person_bp
from app.models.person import Person
from app.models.address import Address
from app.models.address_change import AddressChange

migrate = Migrate()


def create_app(test_config=None):
    app = Flask(__name__)

    # Default configuration
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///persons.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Override configuration when testing
    if test_config:
        app.config.update(test_config)

    # Connect database to Flask
    db.init_app(app)
    migrate.init_app(app, db)

    # Register API routes
    app.register_blueprint(person_bp)

    @app.route("/")
    def home():
        return {
            "message": "Folkayvirlitid API is running!"
        }

    return app
