from app.models.person import Person
from app.database import db

def test_add_address(client):
    # First create a person
    client.post("/api/persons", json={
        "personal_id": "010190-002",
        "first_name": "Maria",
        "last_name": "Marolla"
    })

    # Add an address
    response = client.post(
        "/api/persons/010190-002/address",
        json={
            "country": "Faroe Islands",
            "town": "Torshavn",
            "street": "Testargota",
            "house_number": "1",
            "postal_code": "100",
            "municipality": "Torshavn"
        }
    )

    assert response.status_code == 201
    assert response.json["address"]["street"] == "Testargota"
    assert response.json["address"]["house_number"] == "1"


def test_add_duplicate_address(client):
    client.post("/api/persons", json={
        "personal_id": "020190-000",
        "first_name": "Peter",
        "last_name": "Larsen"
    })

    address_data = {
        "country": "Faroe Islands",
        "town": "Torshavn",
        "street": "Testargota",
        "house_number": "1",
        "postal_code": "100",
        "municipality": "Torshavn"
    }

    first_response = client.post(
        "/api/persons/020190-000/address",
        json=address_data
    )

    second_response = client.post(
        "/api/persons/020190-000/address",
        json=address_data
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409

def test_add_address_to_non_existing_person(client):
    response = client.post(
        "/api/persons/060190-001/address",
        json={
            "country": "Faroe Islands",
            "town": "Torshavn",
            "street": "Testargota",
            "house_number": "1",
            "postal_code": "100",
            "municipality": "Torshavn"
        }
    )

    assert response.status_code == 404
    assert response.json == {"404": "Person not found"}

def test_update_address(client):
    # Create person
    client.post("/api/persons", json={
        "personal_id": "030190-009",
        "first_name": "Anna",
        "last_name": "Petersen"
    })

    # Add original address
    client.post("/api/persons/030190-009/address", json={
        "country": "Faroe Islands",
        "town": "Torshavn",
        "street": "Testargota",
        "house_number": "1",
        "postal_code": "100",
        "municipality": "Torshavn"
    })

    # Update address
    response = client.put(
        "/api/persons/030190-009/address",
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
    assert response.json["address_change"]["old_address"]["street"] == "Testargota"
    assert response.json["address_change"]["new_address"]["street"] == "Nyggjagota"

def test_update_address_without_existing_address(client):
    # Create person without an address
    client.post("/api/persons", json={
        "personal_id": "040190-007",
        "first_name": "Peter",
        "last_name": "Larsen"
    })

    response = client.put(
        "/api/persons/040190-007/address",
        json={
            "country": "Faroe Islands",
            "town": "Torshavn",
            "street": "Testargota",
            "house_number": "1",
            "postal_code": "100",
            "municipality": "Torshavn"
        }
    )

    assert response.status_code == 409

def test_add_address_missing_field(client):
    # Create person
    client.post("/api/persons", json={
        "personal_id": "050190-005",
        "first_name": "Maria",
        "last_name": "Marolla"
    })

    # Add address without municipality
    response = client.post(
        "/api/persons/050190-005/address",
        json={
            "country": "Faroe Islands",
            "town": "Torshavn",
            "street": "Testargota",
            "house_number": "1",
            "postal_code": "100"
        }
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
            "street": "Testargota",
            "house_number": "1",
            "postal_code": "100",
            "municipality": "Torshavn"
        }
    )

    assert response.status_code == 404
    assert response.json == {"404": "Person not found"}

def test_update_address_empty_body(client):
    client.post("/api/persons", json={
        "personal_id": "010190-002",
        "first_name": "Anna",
        "last_name": "Test"
    })

    client.post("/api/persons/010190-002/address", json={
        "country": "Faroe Islands",
        "town": "Torshavn",
        "street": "Testargota",
        "house_number": "1",
        "postal_code": "100",
        "municipality": "Torshavn"
    })

    response = client.put(
        "/api/persons/010190-002/address"
    )

    assert response.status_code == 400
    assert response.json == {"400": "JSON data is required"}

def test_update_address_with_json_list(client):
    client.post("/api/persons", json={
        "personal_id": "010190-002",
        "first_name": "Anna",
        "last_name": "Test"
    })

    client.post("/api/persons/010190-002/address", json={
        "country": "Faroe Islands",
        "town": "Torshavn",
        "street": "Testargota",
        "house_number": "1",
        "postal_code": "100",
        "municipality": "Torshavn"
    })

    response = client.put(
        "/api/persons/010190-002/address",
        json=[]
    )

    assert response.status_code == 400
    assert response.json == {
        "400": "Request body must be a JSON object"
    }

def test_update_address_missing_field(client):
    client.post("/api/persons", json={
        "personal_id": "010190-002",
        "first_name": "Anna",
        "last_name": "Test"
    })

    client.post("/api/persons/010190-002/address", json={
        "country": "Faroe Islands",
        "town": "Torshavn",
        "street": "Testargota",
        "house_number": "1",
        "postal_code": "100",
        "municipality": "Torshavn"
    })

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
    client.post("/api/persons", json={
        "personal_id": "010190-002",
        "first_name": "Anna",
        "last_name": "Test"
    })

    client.post("/api/persons/010190-002/address", json={
        "country": "Faroe Islands",
        "town": "Torshavn",
        "street": "Testargota",
        "house_number": "1",
        "postal_code": "100",
        "municipality": "Torshavn"
    })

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
    client.post("/api/persons", json={
        "personal_id": "010190-002",
        "first_name": "Anna",
        "last_name": "Test"
    })

    client.post("/api/persons/010190-002/address", json={
        "country": "Faroe Islands",
        "town": "Torshavn",
        "street": "Testargota",
        "house_number": "1",
        "postal_code": "100",
        "municipality": "Torshavn"
    })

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
    client.post("/api/persons", json={
        "personal_id": "010190-002",
        "first_name": "Anna",
        "last_name": "Test"
    })

    client.post("/api/persons/010190-002/address", json={
        "country": "Faroe Islands",
        "town": "Torshavn",
        "street": "Testargota",
        "house_number": "1",
        "postal_code": "100",
        "municipality": "Torshavn"
    })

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
    client.post("/api/persons", json={
        "personal_id": "010190-002",
        "first_name": "Anna",
        "last_name": "Test"
    })

    client.post("/api/persons/010190-002/address", json={
        "country": "Faroe Islands",
        "town": "Torshavn",
        "street": "Testargota",
        "house_number": "1",
        "postal_code": "100",
        "municipality": "Torshavn"
    })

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

    assert person.address.town == "Torshavn"
    assert person.address.street == "Testargota"
