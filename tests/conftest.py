"""Isolated fixtures for registration tests and the person lookup API contract."""

from datetime import date
from pathlib import Path
import sys

import pytest

# The project is an application directory rather than an installed package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app
from app.database import db
from app.models.address import Address
from app.models.person import Person


CLIENT_AGENCIES = {
    "DEV/GOV/AKSTOVAN/API": "akstovan",
    "DEV/GOV/TAKS/API": "taks",
}


@pytest.fixture
def _lookup_environment(monkeypatch):
    """Prevent host configuration from affecting isolated test applications."""
    for variable in (
        "DATABASE_URL",
        "PERSON_LOOKUP_MODE",
        "XROAD_AKSTOVAN_CLIENT",
        "XROAD_TAKS_CLIENT",
        "XROAD_TRUSTED_PROXIES",
    ):
        monkeypatch.delenv(variable, raising=False)


@pytest.fixture
def client(_lookup_environment):
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "PERSON_LOOKUP_MODE": "database",
        "XROAD_CLIENT_AGENCIES": dict(CLIENT_AGENCIES),
        "XROAD_TRUSTED_PROXIES": ["127.0.0.1"],
    })

    with app.app_context():
        db.create_all()

        yield app.test_client()

        db.session.remove()
        db.drop_all()


@pytest.fixture(params=["stub", "database"])
def lookup_mode(request):
    """Exercise the same public API contract against both lookup modes."""
    return request.param


@pytest.fixture
def make_app(_lookup_environment):
    """Build apps without ever creating or dropping a non-memory database."""
    applications = []

    def factory(
        mode="stub", *, overrides=None, seed=True, initialize_database=None
    ):
        config = {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SQLALCHEMY_TRACK_MODIFICATIONS": False,
            "PERSON_LOOKUP_MODE": mode,
            "XROAD_CLIENT_AGENCIES": dict(CLIENT_AGENCIES),
            "XROAD_TRUSTED_PROXIES": ["127.0.0.1"],
        }
        if overrides:
            config.update(overrides)
        if initialize_database is None:
            initialize_database = config["PERSON_LOOKUP_MODE"] == "database"
        if initialize_database:
            assert config["SQLALCHEMY_DATABASE_URI"] == "sqlite:///:memory:", (
                "Test fixtures may initialize only an in-memory database"
            )

        application = create_app(config)
        applications.append((application, initialize_database))
        if initialize_database:
            with application.app_context():
                db.create_all()
                if seed:
                    address = Address(
                        id=731,
                        country="Faroe Islands",
                        town="Tórshavn",
                        street="Example Street",
                        house_number="12A",
                        postal_code="010",
                        municipality="Tórshavn",
                    )
                    complete_person = Person(
                        id=947,
                        personal_id="010100-002",
                        first_name="Anna",
                        middle_name="Maria",
                        last_name="Example",
                        occupation="Fictional confidential occupation",
                        gender="Female",
                        date_of_birth=date(2000, 1, 1),
                        place_of_birth="Tórshavn",
                        address=address,
                    )

                    incomplete_person = Person(
                        id=948,
                        personal_id="020200-003",
                        first_name="Fictional",
                        last_name="MissingFields",
                        occupation="Another confidential occupation",
                        gender="Male",
                        date_of_birth=date(2000, 2, 2),
                        place_of_birth="Tórshavn",
                        address=address,
                    )

                    db.session.add_all(
                        [address, complete_person, incomplete_person]
                    )
                    db.session.commit()
                    # Assign after insertion so a column default cannot replace NULL.
                    incomplete_person.middle_name = None
                    db.session.commit()
        return application

    try:
        yield factory
    finally:
        for application, initialized in reversed(applications):
            if initialized:
                with application.app_context():
                    try:
                        db.session.remove()
                        db.drop_all()
                    finally:
                        db.session.remove()
                        db.engine.dispose()


@pytest.fixture
def app(make_app, lookup_mode):
    return make_app(lookup_mode)


@pytest.fixture
def lookup_client(app):
    return app.test_client()
