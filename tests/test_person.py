import pytest

from app import create_app
from app.database import db


@pytest.fixture
def client():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"
    })

    with app.app_context():
        db.create_all()

        yield app.test_client()

        db.session.remove()
        db.drop_all()


def test_get_all_persons_empty(client):
    response = client.get("/api/persons")

    assert response.status_code == 200
    assert response.json == []


def test_create_person(client):
    response = client.post("/api/persons", json={
        "personal_id": "TEST001",
        "first_name": "Anna",
        "middle_name": "Maria",
        "last_name": "Test",
        "occupation": "Student"
    })

    assert response.status_code == 201
    assert response.json["personal_id"] == "TEST001"
    assert response.json["first_name"] == "Anna"


def test_create_duplicate_person(client):
    person_data = {
        "personal_id": "TEST001",
        "first_name": "Anna",
        "last_name": "Test"
    }

    first_response = client.post(
        "/api/persons", json=person_data
    )
    second_response = client.post(
        "/api/persons", json=person_data
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_create_person_missing_last_name(client):
    response = client.post("/api/persons", json={
        "personal_id": "TEST002",
        "first_name": "Peter"
    })

    assert response.status_code == 400
    assert response.json == {
        "400": "last_name is required"
    }


def test_add_address(client):
    # First create a person
    client.post("/api/persons", json={
        "personal_id": "TEST003",
        "first_name": "Maria",
        "last_name": "Test"
    })

    # Add an address
    response = client.post(
        "/api/persons/TEST003/address",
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
        "personal_id": "TEST004",
        "first_name": "Peter",
        "last_name": "Test"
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
        "/api/persons/TEST004/address",
        json=address_data
    )

    second_response = client.post(
        "/api/persons/TEST004/address",
        json=address_data
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_get_address_history(client):
    client.post("/api/persons", json={
        "personal_id": "TEST005",
        "first_name": "Anna",
        "last_name": "Test"
    })

    first_address = {
        "country": "Faroe Islands",
        "town": "Torshavn",
        "street": "Testargota",
        "house_number": "1",
        "postal_code": "100",
        "municipality": "Torshavn"
    }

    second_address = {
        "country": "Faroe Islands",
        "town": "Klaksvik",
        "street": "Nyggjagota",
        "house_number": "5",
        "postal_code": "700",
        "municipality": "Klaksvik"
    }

    client.post(
        "/api/persons/TEST005/address",
        json=first_address
    )

    update_response = client.put(
        "/api/persons/TEST005/address",
        json=second_address
    )

    assert update_response.status_code == 200

    history_response = client.get(
        "/api/persons/TEST005/address-history"
    )

    assert history_response.status_code == 200
    assert len(history_response.json) == 1
    assert history_response.json[0]["old_address"]["street"] == "Testargota"
    assert history_response.json[0]["new_address"]["street"] == "Nyggjagota"
