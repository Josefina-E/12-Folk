"""Read-only person lookup; the same contract is used in stub and database mode."""

from copy import deepcopy
from datetime import date
import re

from flask import current_app

from app.database import db
from app.models.person import Person


# These are fictional fixtures, not real registry records.
STUB_PERSONS = {
    "010100-002": {
        "first_name": "Anna",
        "middle_name": "Maria",
        "last_name": "Example",
        "date_of_birth": date(2000, 1, 1),
        "place_of_birth": "Tórshavn",
        "address": {
            "country": "Faroe Islands",
            "town": "Tórshavn",
            "street": "Example Street",
            "house_number": "12A",
            "postal_code": "010",
            "municipality": "Tórshavn",
        },
    },
    "020200-003": {
        "first_name": "Bo",
        "middle_name": "",
        "last_name": "Example",
        "date_of_birth": None,
        "place_of_birth": None,
        "address": None,
    },
}

ADDRESS_FIELDS = (
    "country", "town", "street", "house_number", "postal_code", "municipality"
)


def is_valid_personal_id(personal_id):
    """Validate structure only, as specified; do not infer a century or gender."""
    return isinstance(personal_id, str) and re.fullmatch(
        r"[0-9]{6}-[0-9]{3}", personal_id
    ) is not None


def get_person_data(personal_id):
    """Return a person-data dictionary or None. Never write to the database."""
    if current_app.config["PERSON_LOOKUP_MODE"] == "stub":
        return deepcopy(STUB_PERSONS.get(personal_id))

    person = db.session.execute(
        db.select(Person).where(Person.personal_id == personal_id)
    ).scalar_one_or_none()
    if person is None:
        return None

    address = None
    if person.address is not None:
        address = {
            field: getattr(person.address, field) for field in ADDRESS_FIELDS
        }
    return {
        "first_name": person.first_name,
        "middle_name": person.middle_name or "",
        "last_name": person.last_name,
        "date_of_birth": person.date_of_birth,
        "place_of_birth": person.place_of_birth,
        "address": address,
    }


def format_birth_date(value):
    """Serialize the stored date, including zero-padded days/months/years."""
    if value is None:
        return None
    return f"{value.day:02d}.{value.month:02d}.{value.year:04d}"


def build_person_response(person, agency):
    """Use explicit allowlists: never return Person.to_dict() for this endpoint."""
    payload = {
        "first_name": person["first_name"],
        "middle_name": person["middle_name"] or "",
        "last_name": person["last_name"],
    }
    if agency == "akstovan":
        payload["date_of_birth"] = format_birth_date(person["date_of_birth"])
        payload["place_of_birth"] = person["place_of_birth"]
    elif agency == "taks":
        payload["address"] = person["address"]
    else:
        # A configuration/programming error must not disclose either schema.
        raise ValueError("Unrecognized response agency")
    return payload
