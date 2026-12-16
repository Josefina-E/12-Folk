def valid_person_data():
    return {
        "personal_id": "010190-002",
        "first_name": "Anna",
        "middle_name": "Maria",
        "last_name": "Petersen",
        "occupation": "Nurse",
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

def test_get_all_persons_empty(client):
    response = client.get("/api/persons")

    assert response.status_code == 200
    assert response.json == []


def test_create_person(client):
    response = client.post(
        "/api/persons", json=valid_person_data()
    )

    assert response.status_code == 201
    assert response.json["personal_id"] == "010190-002"
    assert response.json["first_name"] == "Anna"


def test_create_duplicate_person(client):
    person_data = valid_person_data()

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
        "personal_id": "020190-001",
        "first_name": "Peter"
    })

    assert response.status_code == 400
    assert response.json == {
        "400": "last_name is required"
    }

def test_get_one_person(client):
    client.post(
        "/api/persons", json=valid_person_data()
    )

    response = client.get(
        "/api/persons/010190-002",
        headers={"X-Road-Client": "DEV/GOV/TAKS/API"},
    )

    print(response.json)

    assert response.status_code == 200

def test_get_non_existing_person(client):
    response = client.get(
        "/api/persons/999999-999",
        headers={"X-Road-Client": "DEV/GOV/TAKS/API"},
    )

    assert response.status_code == 404
    assert response.json == {"404": "Person not found"}

def test_create_person_empty_body(client):
    response = client.post("/api/persons")

    assert response.status_code == 400
    assert response.json == {"400": "JSON data is required"}

def test_create_person_with_json_list(client):
    response = client.post("/api/persons", json=[])

    assert response.status_code == 400
    assert response.json == {
        "400": "Request body must be a JSON object"
    }


def test_create_person_with_whitespace_name(client):
    response = client.post("/api/persons", json={
        "personal_id": "020190-001",
        "first_name": "   ",
        "last_name": "Larsen"
    })

    assert response.status_code == 400
    assert response.json == {
        "400": "first_name is required"
    }


def test_create_person_with_number_as_name(client):
    response = client.post("/api/persons", json={
        "personal_id": "030190-003",
        "first_name": 123,
        "last_name": "Joensen"
    })

    assert response.status_code == 400
    assert response.json == {
        "400": "first_name must be text"
    }


def test_create_person_with_long_personal_id(client):
    response = client.post("/api/persons", json={
        "personal_id": "040190-0040",
        "first_name": "Anna",
        "last_name": "Jacobsen"
    })

    assert response.status_code == 400
    assert response.json == {
        "400": "personal_id must not exceed 10 characters"
    }

def test_create_person_with_long_first_name(client):
    response = client.post("/api/persons", json={
        "personal_id": "050190-007",
        "first_name": "A" * 101,
        "last_name": "Poulsen"
    })

    assert response.status_code == 400
    assert response.json == {
        "400": "first_name must not exceed 100 characters"
    }


def test_create_person_strips_whitespace(client):
    person_data = valid_person_data()

    person_data["personal_id"] = " 010190-002 "
    person_data["first_name"] = " Anna "
    person_data["last_name"] = " Larsen "

    response = client.post("/api/persons", json=person_data)

    assert response.status_code == 201
    assert response.json["personal_id"] == "010190-002"
    assert response.json["first_name"] == "Anna"
    assert response.json["last_name"] == "Larsen"
