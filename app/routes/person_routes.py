import re

from flask import Blueprint, current_app, request, jsonify
from app.models.person import Person
from app.models.address import Address
from app.models.address_change import AddressChange
from app.database import db
from app.security.xroad import get_requesting_agency
from app.security.auth import api_login_required
from app.services.person_lookup import (
    build_person_response, get_person_data, is_valid_personal_id,
)
from datetime import datetime


def validate_personal_id(personal_id):
    # Check format: DDMMYY-XXX
    if not isinstance(personal_id, str):
        return False

    if not re.fullmatch(r"\d{6}-\d{3}", personal_id):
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
        "place_of_birth": 150,
    }

    required_fields = [
        "personal_id",
        "first_name",
        "last_name",
        "gender",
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

    # Validate date of birth
    date_value = data.get("date_of_birth")

    if not isinstance(date_value, str) or not date_value.strip():
        return None, "date_of_birth is required"

    try:
        cleaned_data["date_of_birth"] = datetime.strptime(
            date_value.strip(), "%d-%m-%Y"
        ).date()
    except ValueError:
        return None, "date_of_birth must use DD-MM-YYYY format"

    # Validate address
    address_data = data.get("address")

    if not isinstance(address_data, dict):
        return None, "address must be a JSON object"

    address_lengths = {
        "country": 100,
        "town": 100,
        "street": 150,
        "house_number": 20,
        "postal_code": 20,
        "municipality": 100
    }

    cleaned_address = {}

    for field, max_length in address_lengths.items():
        value = address_data.get(field)

        if value is None:
            return None, f"{field} is required"

        if not isinstance(value, str):
            return None, f"{field} must be text"

        value = value.strip()

        if not value:
            return None, f"{field} is required"

        if len(value) > max_length:
            return None, f"{field} must not exceed {max_length} characters"

        cleaned_address[field] = value

    cleaned_data["address"] = cleaned_address

    return cleaned_data, None


# GET all persons
@person_bp.route("/api/persons", methods=["GET"])
@api_login_required
def get_persons():
    persons = Person.query.all()

    return jsonify([person.to_dict() for person in persons]), 200


# GET one person by personal ID
# X-Road access for Akstovan and TAKS
@person_bp.route("/api/persons/<personal_id>", methods=["GET"])
def get_person(personal_id):
    # Check the caller first: do not reveal whether a person exists to strangers.
    agency = get_requesting_agency()

    if agency is None:
        return _lookup_response({"403": "Access denied"}, 403)

    if not is_valid_personal_id(personal_id):
        return _lookup_response({"400": "Invalid personal ID"}, 400)

    try:
        person = get_person_data(personal_id)

        if person is None:
            return _lookup_response({"404": "Person not found"}, 404)

        return _lookup_response(build_person_response(person, agency), 200)

    except Exception as error:
        db.session.rollback()

        # Log only the error type, not private person data or exception text.
        current_app.logger.error(
            "Person lookup failed (%s)", type(error).__name__)

        return _lookup_response(
            {"500": "Unable to retrieve person information"}, 500
        )


def _lookup_response(payload, status):
    response = jsonify(payload)

    # Prevent an intermediary from reusing one agency's private response.
    response.headers["Cache-Control"] = "no-store"

    return response, status


# POST a new person
@person_bp.route("/api/persons", methods=["POST"])
@api_login_required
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

    try:
        # Create the address
        address = Address(
            country=cleaned_data["address"]["country"],
            town=cleaned_data["address"]["town"],
            street=cleaned_data["address"]["street"],
            house_number=cleaned_data["address"]["house_number"],
            postal_code=cleaned_data["address"]["postal_code"],
            municipality=cleaned_data["address"]["municipality"]
        )

        # Create the person and connect the address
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

        db.session.add(person)
        db.session.commit()

        return jsonify(person.to_dict()), 201

    except Exception as error:
        db.session.rollback()

        current_app.logger.error(
            "Person registration failed (%s)", type(error).__name__
        )

        return jsonify({"500": "Unable to register person"}), 500


# POST an address for a person
@person_bp.route("/api/persons/<personal_id>/address", methods=["POST"])
@api_login_required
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

    required_fields = [
        "country",
        "town",
        "street",
        "house_number",
        "postal_code",
        "municipality"
    ]

    for field in required_fields:
        if not data.get(field):
            return jsonify({"400": f"{field} is required"}), 400

    address = Address(
        country=data["country"],
        town=data["town"],
        street=data["street"],
        house_number=data["house_number"],
        postal_code=data["postal_code"],
        municipality=data["municipality"]
    )

    db.session.add(address)
    person.address = address
    db.session.commit()

    return jsonify(person.to_dict()), 201


# PUT to update a person's address
@person_bp.route("/api/persons/<personal_id>/address", methods=["PUT"])
@api_login_required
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

    if not isinstance(data, dict):
        return jsonify({"400": "Request body must be a JSON object"}), 400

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
            return jsonify({"400": f"{field} is required"}), 400

        if not isinstance(value, str):
            return jsonify({"400": f"{field} must be text"}), 400

        value = value.strip()

        if not value:
            return jsonify({"400": f"{field} is required"}), 400

        if len(value) > max_length:
            return jsonify({
                "400": f"{field} must not exceed {max_length} characters"
            }), 400

        cleaned_data[field] = value

    # Save the old address before creating the new one
    old_address = person.address

    new_address = Address(
        country=cleaned_data["country"],
        town=cleaned_data["town"],
        street=cleaned_data["street"],
        house_number=cleaned_data["house_number"],
        postal_code=cleaned_data["postal_code"],
        municipality=cleaned_data["municipality"]
    )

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
@api_login_required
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


# Internal person search for authenticated staff
@person_bp.route("/api/internal/persons/<personal_id>", methods=["GET"])
@api_login_required
def search_person(personal_id):

    if not validate_personal_id(personal_id):
        return jsonify({"400": "Invalid personal ID"}), 400

    person = Person.query.filter_by(
        personal_id=personal_id
    ).first()

    if not person:
        return jsonify({"404": "Person not found"}), 404

    return _lookup_response(person.to_dict(), 200)