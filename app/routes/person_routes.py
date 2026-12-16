import re

from flask import Blueprint, current_app, request, jsonify
from app.models.person import Person
from app.models.address import Address
from app.models.address_change import AddressChange
from app.database import db
from app.security.xroad import get_requesting_agency
from app.services.person_lookup import (
    build_person_response, get_person_data, is_valid_personal_id,
)
from datetime import datetime


def validate_personal_id(personal_id):
    # Check format: DDMMYY-XXX
    if not isinstance(personal_id, str):
        return False

    if not re.fullmatch(r"[0-9]{6}-[0-9]{3}", personal_id):
        return False

    digits = personal_id.replace("-", "")

    # Check whether the birth date is valid
    day = int(digits[0:2])
    month = int(digits[2:4])
    year = int(digits[4:6])
    personal_id = int(digits[6])

    if personal_id <= 4:
        possible_years = [1900 + year]
    else:
        possible_years = [1900 + year, 2000 + year]

    valid_date = False

    for full_year in possible_years:
        try:
            datetime(full_year, month, day)
            valid_date = True
            break
        except ValueError:
            continue

    if not valid_date:
        return False

    # Modulus-11 check
    weights = [3, 2, 7, 6, 5, 4, 3, 2, 1]

    total = sum(
        int(digit) * weight
        for digit, weight in zip(digits, weights)
    )

    return total % 11 == 0


person_bp = Blueprint("persons", __name__)

def validate_person_data(data):
    if not isinstance(data, dict):
        return None, "Request body must be a JSON object"

    field_lengths = {
        "personal_id": 10,
        "first_name": 100,
        "middle_name": 100,
        "last_name": 100,
        "occupation": 100,
        "gender": 50,
        "date_of_birth": 10,
        "place_of_birth": 150
    }

    required_fields = [
        "personal_id",
        "first_name",
        "last_name",
        "gender",
        "date_of_birth",
        "place_of_birth"
    ]

    cleaned_data = {}

    for field, max_length in field_lengths.items():
        value = data.get(field, "")

        if not isinstance(value, str):
            return None, f"{field} must be text"

        value = value.strip()

        if field in required_fields and not value:
            return None, f"{field} is required"

        if len(value) > max_length:
            return None, f"{field} must not exceed {max_length} characters"

        cleaned_data[field] = value

    if not validate_personal_id(cleaned_data["personal_id"]):
        return None, "personal_id must be a valid Faroese personal ID"

    # Validate gender
    if cleaned_data["gender"] not in ["Male", "Female"]:
        return None, "Invalid gender"

    # Validate date of birth
    try:
        birth_date = datetime.strptime(
            cleaned_data["date_of_birth"],
            "%Y-%m-%d"
        ).date()

    except ValueError:
        return None, "Invalid date of birth"

    if birth_date > datetime.now().date():
        return None, "Date of birth cannot be in the future"

    personal_id = cleaned_data["personal_id"]

    if birth_date.strftime("%d%m%y") != personal_id[:6]:
        return None, "Date of birth must match personal ID"

    if birth_date.year // 100 not in (
        [19] if int(personal_id[7]) <= 4 else [19, 20]
    ):
        return None, "Date of birth must match personal ID"

    cleaned_data["date_of_birth"] = birth_date

    return cleaned_data, None

# GET all persons
@person_bp.route("/api/persons", methods=["GET"])
def get_persons():
    persons = Person.query.all()

    return jsonify([person.to_dict() for person in persons]), 200


# GET one person by personal ID
@person_bp.route("/api/persons/<personal_id>", methods=["GET"])
def get_person(personal_id):

    # Check the caller first
    agency = get_requesting_agency()

    if agency is None:
        return _lookup_response({"403": "Access denied"}, 403)

    if not is_valid_personal_id(personal_id):
        return _lookup_response({"400": "Invalid personal ID"}, 400)

    try:
        person = get_person_data(personal_id)

        if person is None:
            return _lookup_response({"404": "Person not found"}, 404)

        return _lookup_response(
            build_person_response(person, agency), 200
        )

    except Exception as error:
        db.session.rollback()

        current_app.logger.error(
            "Person lookup failed (%s)", type(error).__name__
        )

        return _lookup_response(
            {"500": "Unable to retrieve person information"}, 500
        )


def _lookup_response(payload, status):
    response = jsonify(payload)

    response.headers["Cache-Control"] = "no-store"

    return response, status


# Internal person search for the local prototype
@person_bp.route("/api/internal/persons/<personal_id>", methods=["GET"])
def search_person(personal_id):

    # Disabled unless explicitly enabled for local testing
    if not current_app.config.get("LOCAL_GUI_TESTING", False):
        return jsonify({"403": "Access denied"}), 403

    if not validate_personal_id(personal_id):
        return jsonify({"400": "Invalid personal ID"}), 400

    person = Person.query.filter_by(
        personal_id=personal_id
    ).first()

    if not person:
        return jsonify({"404": "Person not found"}), 404

    return _lookup_response(person.to_dict(), 200)

# POST a new person with an address
@person_bp.route("/api/persons", methods=["POST"])
def add_person():
    data = request.get_json(silent=True)

    if data is None:
        return jsonify({"400": "JSON data is required"}), 400

    if not isinstance(data, dict):
        return jsonify({"400": "Request body must be a JSON object"}), 400

    cleaned_data, error = validate_person_data(data)

    if error:
        return jsonify({"400": error}), 400

    existing_person = Person.query.filter_by(
        personal_id=cleaned_data["personal_id"]
    ).first()

    if existing_person:
        return jsonify({"409": "Person already exists"}), 409

    # Validate address information
    address_data = data.get("address")

    if not isinstance(address_data, dict):
        return jsonify({"400": "Address information is required"}), 400

    cleaned_address, error = validate_address_data(address_data)

    if error:
        return jsonify({"400": error}), 400

    # Create address
    address = Address(**cleaned_address)

    # Create person
    person = Person(
        personal_id=cleaned_data["personal_id"],
        first_name=cleaned_data["first_name"],
        middle_name=cleaned_data.get("middle_name", ""),
        last_name=cleaned_data["last_name"],
        occupation=cleaned_data.get("occupation", ""),
        gender=cleaned_data["gender"],
        date_of_birth=cleaned_data["date_of_birth"],
        place_of_birth=cleaned_data["place_of_birth"],
        address=address
    )

    # Save person and address in the same transaction
    try:
        db.session.add(address)
        db.session.add(person)
        db.session.commit()

    except Exception as error:
        db.session.rollback()

        current_app.logger.error(
            "Registration failed (%s)", type(error).__name__
        )

        return jsonify({
            "500": "Unable to register person and address"
        }), 500

    return jsonify(person.to_dict()), 201


def validate_address_data(data):
    if not isinstance(data, dict):
        return None, "Request body must be a JSON object"

    field_lengths = {
        "country": 100,
        "town": 100,
        "street": 150,
        "house_number": 20,
        "postal_code": 20,
        "municipality": 100
    }

    cleaned_data = {}

    for field, max_length in field_lengths.items():
        value = data.get(field)

        if value is None:
            return None, f"{field} is required"

        if not isinstance(value, str):
            return None, f"{field} must be text"

        value = value.strip()

        if not value:
            return None, f"{field} is required"

        if len(value) > max_length:
            return None, f"{field} must not exceed {max_length} characters"

        cleaned_data[field] = value

    return cleaned_data, None

# POST an address for an existing person without an address
@person_bp.route("/api/persons/<personal_id>/address", methods=["POST"])
def add_address(personal_id):
    person = Person.query.filter_by(
        personal_id=personal_id
    ).first()

    if not person:
        return jsonify({"404": "Person not found"}), 404

    data = request.get_json(silent=True)

    if data is None:
        return jsonify({"400": "JSON data is required"}), 400

    if person.address:
        return jsonify({"409": "Person already has an address"}), 409

    cleaned_data, error = validate_address_data(data)

    if error:
        return jsonify({"400": error}), 400

    address = Address(**cleaned_data)

    db.session.add(address)
    person.address = address
    db.session.commit()

    return jsonify(person.to_dict()), 201


# PUT to update a person's address
@person_bp.route("/api/persons/<personal_id>/address", methods=["PUT"])
def update_address(personal_id):
    person = Person.query.filter_by(
        personal_id=personal_id
    ).first()

    if not person:
        return jsonify({"404": "Person not found"}), 404

    if not person.address:
        return jsonify({"409": "Person does not have an address yet"}), 409

    data = request.get_json(silent=True)

    if data is None:
        return jsonify({"400": "JSON data is required"}), 400

    cleaned_data, error = validate_address_data(data)

    if error:
        return jsonify({"400": error}), 400

    # Save the old address before creating the new one
    old_address = person.address

    new_address = Address(**cleaned_data)

    db.session.add(new_address)
    db.session.flush()

    address_change = AddressChange(
        person=person,
        old_address=old_address,
        new_address=new_address
    )

    person.address = new_address

    db.session.add(address_change)
    db.session.commit()

    return jsonify({
        "message": "Address updated successfully",
        "person": person.to_dict(),
        "address_change": address_change.to_dict()
    }), 200


# GET address history for a person
@person_bp.route("/api/persons/<personal_id>/address-history", methods=["GET"])
def get_address_history(personal_id):
    person = Person.query.filter_by(
        personal_id=personal_id
    ).first()

    if not person:
        return jsonify({"404": "Person not found"}), 404

    address_changes = AddressChange.query.filter_by(
        person_id=person.id
    ).order_by(AddressChange.change_date.desc()).all()

    return jsonify([
        change.to_dict() for change in address_changes
    ]), 200