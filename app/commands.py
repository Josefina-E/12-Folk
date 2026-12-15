"""Explicit development commands. No demo records are created at startup."""

import click

from app.database import db
from app.models.address import Address
from app.models.person import Person
from app.services.person_lookup import STUB_PERSONS


def register_commands(app):
    @app.cli.command("seed-lookup-demo")
    def seed_lookup_demo():
        """Add fictional lookup fixtures after running `flask db upgrade`."""
        if app.config["PERSON_LOOKUP_MODE"] != "database":
            raise click.ClickException("Set PERSON_LOOKUP_MODE=database first.")
        added = 0
        for personal_id, values in STUB_PERSONS.items():
            existing = db.session.execute(
                db.select(Person).where(Person.personal_id == personal_id)
            ).scalar_one_or_none()
            if existing is not None:
                continue  # Never overwrite a record merely to create demo data.
            person = Person(
                personal_id=personal_id,
                first_name=values["first_name"],
                middle_name=values["middle_name"],
                last_name=values["last_name"],
                date_of_birth=values["date_of_birth"],
                place_of_birth=values["place_of_birth"],
            )
            if values["address"] is not None:
                person.address = Address(**values["address"])
            db.session.add(person)
            added += 1
        db.session.commit()
        click.echo(f"Added {added} fictional person fixture(s); existing records unchanged.")
