import os
from ipaddress import ip_network
from pathlib import Path

from flask import Flask, render_template
from flask_migrate import Migrate

from app.commands import register_commands
from app.database import db
from app.routes.person_routes import person_bp
from app.models.person import Person
from app.models.address import Address
from app.models.address_change import AddressChange
from app.routes.statistics_routes import statistics_bp

migrate = Migrate()


def create_app(test_config=None):
    app = Flask(__name__)

    app.config["LOCAL_GUI_TESTING"] = (
    os.environ.get("LOCAL_GUI_TESTING") == "1"
    )

    clients = {}
    for variable, agency in (
        ("XROAD_AKSTOVAN_CLIENT", "akstovan"),
        ("XROAD_TAKS_CLIENT", "taks"),
    ):
        client_id = os.environ.get(variable, "").strip()
        if client_id:
            if client_id in clients:
                raise ValueError(
                    "Agency subsystem identifiers must be distinct")
            clients[client_id] = agency

    app.config.from_mapping(
        XROAD_FOLK_CLIENT=os.environ.get(
            "XROAD_FOLK_CLIENT", ""
        ),
        XROAD_TAKS_URL=os.environ.get(
            "XROAD_TAKS_URL", ""
        ),
        XROAD_AKSTOVAN_URL=os.environ.get(
            "XROAD_AKSTOVAN_URL", ""
        ),
        SQLALCHEMY_DATABASE_URI=os.environ.get(
            "DATABASE_URL", "sqlite:///persons.db"
        ),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        PERSON_LOOKUP_MODE=os.environ.get("PERSON_LOOKUP_MODE", "stub"),
        XROAD_CLIENT_AGENCIES=clients,
        # Empty by default: unconfigured requests must fail closed.
        XROAD_TRUSTED_PROXIES=[
            value.strip()
            for value in os.environ.get("XROAD_TRUSTED_PROXIES", "").split(",")
            if value.strip()
        ],
    )
    if test_config is not None:
        app.config.update(test_config)

    if app.config["PERSON_LOOKUP_MODE"] not in {"stub", "database"}:
        raise ValueError("PERSON_LOOKUP_MODE must be stub or database")
    for value in app.config["XROAD_TRUSTED_PROXIES"]:
        ip_network(value, strict=False)
    if any(
        agency not in {"akstovan", "taks"}
        for agency in app.config["XROAD_CLIENT_AGENCIES"].values()
    ):
        raise ValueError(
            "XROAD_CLIENT_AGENCIES contains an unsupported agency")

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    migrate.init_app(app, db)
    app.register_blueprint(person_bp)
    app.register_blueprint(statistics_bp)
    register_commands(app)

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/add-person")
    def add_person_page():
        return render_template("add_person.html")

    @app.route("/manage-address")
    def manage_address():
        return render_template("manage_address.html")

    @app.route("/statistics/akstovan")
    def akstovan_statistics_page():
        return render_template(
            "statistics.html",
            agency="Akstovan",
            kind="vehicles",
            description="View statistics about registered vehicles."
        )

    @app.route("/statistics/taks")
    def taks_statistics_page():
        return render_template(
            "statistics.html",
            agency="TAKS",
            kind="tax",
            description="View tax and income statistics."
        )

    return app
