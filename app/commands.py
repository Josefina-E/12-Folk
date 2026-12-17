"""Explicit development commands. No demo records are created at startup."""

from datetime import date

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
            raise click.ClickException(
                "Set PERSON_LOOKUP_MODE=database first."
            )

        added = 0

        for personal_id, values in STUB_PERSONS.items():

            existing = db.session.execute(
                db.select(Person).where(
                    Person.personal_id == personal_id
                )
            ).scalar_one_or_none()

            if existing is not None:
                continue

            person = Person(
                personal_id=personal_id,
                first_name=values["first_name"],
                middle_name=values["middle_name"],
                last_name=values["last_name"],
                gender="Female" if personal_id == "010100-002" else "Male",
                date_of_birth=values["date_of_birth"] or date(2000, 2, 2),
                place_of_birth=values["place_of_birth"] or "Tórshavn",
            )

            address_data = values["address"]

            if address_data is None:
                address_data = {
                    "country": "Faroe Islands",
                    "town": "Tórshavn",
                    "street": "Example Street",
                    "house_number": "12A",
                    "postal_code": "010",
                    "municipality": "Tórshavn",
                }

            person.address = Address(**address_data)

            db.session.add(person)
            added += 1

        db.session.commit()

        click.echo(
            f"Added {added} fictional person fixture(s); "
            "existing records unchanged."
        )