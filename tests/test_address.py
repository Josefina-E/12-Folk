from app.models.person import Person
from app.database import db

def valid_person_data(personal_id="010190-002"):
    return {
        "personal_id": personal_id,
        "first_name": "Anna",
        "middle_name": "",
        "last_name": "Petersen",
        "occupation": "",
        "gender": "Female",
        "date_of_birth": "01-01-1990",
        "place_of_birth": "Tórshavn",
        "address": {
            "country": "Faroe Islands",
            "town": "Tórshavn",
            "street": "Testargøta",
            "house_number": "1",
            "postal_code": "100",
            "municipality": "Tórshavn"
        }
    }

def test_add_address(client):
    response = client.post(
        "/api/persons",
        json=valid_person_data()
    )

    assert response.status_code == 201
    assert response.json["address"]["street"] == "Testargøta"
    assert response.json["address"]["house_number"] == "1"

def test_update_address(client):
    # Create person with original address
    client.post(
        "/api/persons", 
        json=valid_person_data("010190-002")
    )

    # Update address
    response = client.put(
        "/api/persons/010190-002/address",
        json={
            "country": "Faroe Islands",
            "town": "Klaksvik",
            "street": "Nyggjagota",
            "house_number": "5",
            "postal_code": "700",
            "municipality": "Klaksvik"
        }
    )

    assert response.status_code == 200
    assert response.json["person"]["address"]["town"] == "Klaksvik"
    assert response.json["person"]["address"]["street"] == "Nyggjagota"
    assert response.json["address_change"]["old_address"]["street"] == "Testargøta"
    assert response.json["address_change"]["new_address"]["street"] == "Nyggjagota"

def test_add_address_missing_field(client):
    person_data = valid_person_data("050190-005")

    # Remove required municipality field
    person_data["address"].pop("municipality")

    response = client.post(
        "/api/persons",
        json=person_data
    )

    assert response.status_code == 400
    assert response.json == {
        "400": "municipality is required"
    }

def test_update_address_for_non_existing_person(client):
    response = client.put(
        "/api/persons/060190-001/address",
        json={
            "country": "Faroe Islands",
            "town": "Torshavn",
            "street": "Testargøta",
            "house_number": "1",
            "postal_code": "100",
            "municipality": "Torshavn"
        }
    )

    assert response.status_code == 404
    assert response.json == {"404": "Person not found"}

def test_update_address_empty_body(client):
    client.post(
        "/api/persons",
        json=valid_person_data("010190-002")
    )

    response = client.put(
        "/api/persons/010190-002/address"
    )

    assert response.status_code == 400
    assert response.json == {"400": "JSON data is required"}

def test_update_address_with_json_list(client):
    client.post(
        "/api/persons",
        json=valid_person_data("010190-002")
    )

    response = client.put(
        "/api/persons/010190-002/address",
        json=[]
    )

    assert response.status_code == 400
    assert response.json == {
        "400": "Request body must be a JSON object"
    }

def test_update_address_missing_field(client):
    client.post(
        "/api/persons",
        json=valid_person_data("010190-002")
    )

    response = client.put(
        "/api/persons/010190-002/address",
        json={
            "country": "Faroe Islands",
            "town": "Klaksvik",
            "street": "Nyggjagota",
            "house_number": "5",
            "postal_code": "700"
        }
    )

    assert response.status_code == 400
    assert response.json == {
        "400": "municipality is required"
    }

def test_update_address_with_empty_street(client):
    client.post(
        "/api/persons",
        json=valid_person_data("010190-002")
    )

    response = client.put(
        "/api/persons/010190-002/address",
        json={
            "country": "Faroe Islands",
            "town": "Klaksvik",
            "street": "   ",
            "house_number": "5",
            "postal_code": "700",
            "municipality": "Klaksvik"
        }
    )

    assert response.status_code == 400
    assert response.json == {
        "400": "street is required"
    }

def test_update_address_with_number_as_street(client):
    client.post(
        "/api/persons",
        json=valid_person_data("010190-002")
    )

    response = client.put(
        "/api/persons/010190-002/address",
        json={
            "country": "Faroe Islands",
            "town": "Klaksvik",
            "street": 123,
            "house_number": "5",
            "postal_code": "700",
            "municipality": "Klaksvik"
        }
    )

    assert response.status_code == 400
    assert response.json == {
        "400": "street must be text"
    }

def test_update_address_with_too_long_street(client):
    client.post(
        "/api/persons",
        json=valid_person_data("010190-002")
    )

    response = client.put(
        "/api/persons/010190-002/address",
        json={
            "country": "Faroe Islands",
            "town": "Klaksvik",
            "street": "A" * 151,
            "house_number": "5",
            "postal_code": "700",
            "municipality": "Klaksvik"
        }
    )

    assert response.status_code == 400
    assert response.json == {
        "400": "street must not exceed 150 characters"
    }


def test_invalid_update_does_not_change_old_address(client):
    client.post(
        "/api/persons",
        json=valid_person_data("010190-002")
    )

    response = client.put(
        "/api/persons/010190-002/address",
        json={
            "country": "Faroe Islands",
            "town": "Klaksvik",
            "street": "   ",
            "house_number": "5",
            "postal_code": "700",
            "municipality": "Klaksvik"
        }
    )

    assert response.status_code == 400

    person = Person.query.filter_by(
        personal_id="010190-002"
    ).first()

    assert person.address.town == "Tórshavn"
    assert person.address.street == "Testargøta"
