"""Run migrations only against disposable SQLite databases created by pytest."""

from pathlib import Path

import pytest
from flask_migrate import upgrade
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.database import db
from app.models.person import Person


MIGRATIONS = str(Path(__file__).resolve().parents[1] / "migrations")


def migration_app(tmp_path):
    return create_app({
        "TESTING": True,
        "PERSON_LOOKUP_MODE": "database",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(tmp_path / "test.db"),
        "XROAD_CLIENT_AGENCIES": {},
        "XROAD_TRUSTED_PROXIES": [],
    })


def test_fresh_database_migrates_and_demo_seeding_is_idempotent(tmp_path):
    app = migration_app(tmp_path)

    with app.app_context():
        upgrade(directory=MIGRATIONS)

        names = {
            column["name"]
            for column in inspect(db.engine).get_columns("persons")
        }

        assert {
            "gender",
            "date_of_birth",
            "place_of_birth",
            "address_id"
        } <= names

        assert db.session.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalar_one() == "9d6912ed9823"

    runner = app.test_cli_runner()

    first = runner.invoke(args=["seed-lookup-demo"])
    assert first.exit_code == 0, first.output
    assert "Added 2 fictional" in first.output

    second = runner.invoke(args=["seed-lookup-demo"])
    assert second.exit_code == 0, second.output
    assert "Added 0 fictional" in second.output

    with app.app_context():
        persons = db.session.execute(
            db.select(Person)
        ).scalars().all()

        assert len(persons) == 2

        anna = next(
            p for p in persons
            if p.personal_id == "010100-002"
        )

        assert anna.date_of_birth.isoformat() == "2000-01-01"
        assert anna.address.postal_code == "010"


def test_upgrade_rejects_incomplete_legacy_person(tmp_path):
    """Incomplete legacy records cannot meet the new required fields."""

    app = migration_app(tmp_path)

    with app.app_context():
        upgrade(
            directory=MIGRATIONS,
            revision="3266173d6d7b"
        )

        db.session.execute(text(
            "INSERT INTO persons "
            "(personal_id, first_name, last_name) "
            "VALUES ('010190-003', 'Existing', 'Example')"
        ))

        db.session.commit()

        with pytest.raises(
            IntegrityError,
            match="NOT NULL constraint failed"
        ):
            upgrade(directory=MIGRATIONS)