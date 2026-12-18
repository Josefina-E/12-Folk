#!/usr/bin/env python3
"""Import the seven supplied fictional people from the 12-Folk project directory."""

import csv
from io import StringIO

PEOPLE_TSV = """111289-409	Dánjal	Martin	Mortensen	Male	11.12.1989	Føroyar	Politistur	Tórshavnar	Tórshavn	100	Tinghúsvegur	5
250501-900	Lea		Simonsen	Female	25.05.2001	Føroyar	Frisørur	Vága	Miðvágur	370	Sandavágsgøta	10
190793-109	Bjarni	Tummas	Poulsen	Male	19.07.1993	Føroyar	Maskinmeistari	Runavíkar	Saltangará	600	Lágabøur	2
080298-218	Vár	Helena	Christiansen	Female	08.02.1998	Danmark	Skrivstovufólk	Tórshavnar	Tórshavn	100	Hoyvíksvegur	25
300486-339	Kári		Hansen	Male	30.04.1986	Føroyar	Lækni	Klaksvíkar	Klaksvík	700	Oman Valrætt	13
041200-804	Birita		Olsen	Female	04.12.2000	Danmark	Lesandi	Tvøroyrar	Tvøroyri	800	Brekkugøta	16
150175-119	Óli	Páll	Petersen	Male	15.01.1975	Føroyar	Handilsmaður	Fuglafjarðar	Fuglafjørður	530	Kirkjuvegur	20
"""

COLUMNS = (
    "personal_id", "first_name", "middle_name", "last_name", "gender",
    "date_of_birth", "place_of_birth", "occupation", "municipality",
    "town", "postal_code", "street", "house_number",
)
ADDRESS_FIELDS = ("municipality", "town", "postal_code", "street", "house_number")


def prepare_people():
    people = []
    for number, row in enumerate(csv.reader(StringIO(PEOPLE_TSV), delimiter="\t"), 1):
        if not row:
            continue
        if len(row) != len(COLUMNS):
            raise ValueError(f"Row {number} has an unexpected number of fields")
        person = dict(zip(COLUMNS, row))
        person["date_of_birth"] = person["date_of_birth"].replace(".", "-")
        address = {field: person.pop(field) for field in ADDRESS_FIELDS}
        address["country"] = "Faroe Islands"
        if not address["municipality"].casefold().endswith(" kommuna"):
            address["municipality"] += " kommuna"
        person["address"] = address
        people.append(person)
    return people


def import_people():
    """Use the existing registration validator; skip existing IDs without changes."""
    from app.database import db
    from app.models.address import Address
    from app.models.person import Person
    from app.routes.person_routes import validate_person_data

    # Validate the entire batch before inserting any person or address.
    prepared = []
    for person in prepare_people():
        cleaned, error = validate_person_data(person)
        if error:
            raise ValueError(f"{person['personal_id']}: {error}")
        prepared.append(cleaned)

    added = 0
    skipped = 0
    try:
        for cleaned in prepared:
            existing = Person.query.filter_by(personal_id=cleaned["personal_id"]).first()
            if existing is not None:
                skipped += 1
                continue
            address = Address(**cleaned.pop("address"))
            db.session.add(Person(**cleaned, address=address))
            added += 1
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return added, skipped


def main():
    # run.py loads the same .env/database configuration as the running application.
    from run import app
    with app.app_context():
        added, skipped = import_people()
        print(f"Added {added} people; skipped {skipped} existing personal IDs.")


if __name__ == "__main__":
    main()
