from flask import Blueprint, request, jsonify
from app.models.person import Person
from app.models.address import Address
from app.models.address_change import AddressChange
from app.database import db

person_bp = Blueprint("persons", __name__)


# GET all persons
@person_bp.route("/api/persons", methods=["GET"])
def get_persons():
    persons = Person.query.all()

    return jsonify([person.to_dict() for person in persons]), 200


# GET one person by personal ID
@person_bp.route("/api/persons/<personal_id>", methods=["GET"])
def get_person(personal_id):
    person = Person.query.filter_by(
        personal_id=personal_id
    ).first()

    if not person:
        return jsonify({"404": "Person not found"}), 404

    return jsonify(person.to_dict()), 200


# POST a new person
@person_bp.route("/api/persons", methods=["POST"])
def add_person():
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"400": "JSON data is required"}), 400

    required_fields = ["personal_id", "first_name", "last_name"]

    for field in required_fields:
        if not data.get(field):
           return jsonify({"400": f"{field} is required"}), 400

    existing_person = Person.query.filter_by(
        personal_id=data["personal_id"]
    ).first()

    if existing_person:
        return jsonify({"409": "Person already exists"}), 409

    person = Person(
        personal_id=data["personal_id"],
        first_name=data["first_name"],
        middle_name=data.get("middle_name", ""),
        last_name=data["last_name"],
        occupation=data.get("occupation", "")
    )

    db.session.add(person)
    db.session.commit()

    return jsonify(person.to_dict()), 201


# POST an address for a person
@person_bp.route("/api/persons/<personal_id>/address", methods=["POST"])
def add_address(personal_id):
    person = Person.query.filter_by(
        personal_id=personal_id
    ).first()

    if not person:
        return jsonify({"404": "Person not found"}), 404

    data = request.get_json(silent=True)
    
    if not data:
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
def update_address(personal_id):
    person = Person.query.filter_by(
        personal_id=personal_id
    ).first()

    if not person:
        return jsonify({"404": "Person not found"}), 404

    if not person.address:
        return jsonify({"409": "Person does not have an address yet"}), 409

    data = request.get_json()

    if not data:
        return jsonify({"400": "JSON data is required"}), 400

    required_fields = [
        "country", "town", "street",
        "house_number", "postal_code", "municipality"
    ]

    for field in required_fields:
        if not data.get(field):
            return jsonify({"400": f"{field} is required"}), 400

    old_address = person.address

    new_address = Address(
        country=data["country"],
        town=data["town"],
        street=data["street"],
        house_number=data["house_number"],
        postal_code=data["postal_code"],
        municipality=data["municipality"]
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