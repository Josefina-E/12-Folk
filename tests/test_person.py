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

def test_get_one_person(client):
    client.post("/api/persons", json={
        "personal_id": "TEST006",
        "first_name": "Anna",
        "last_name": "Test"
    })

    response = client.get("/api/persons/TEST006")

    assert response.status_code == 200
    assert response.json["personal_id"] == "TEST006"
    assert response.json["first_name"] == "Anna"

def test_get_non_existing_person(client):
    response = client.get("/api/persons/TEST999")

    assert response.status_code == 404
    assert response.json == {"404": "Person not found"}

def test_create_person_empty_body(client):
    response = client.post("/api/persons")

    assert response.status_code == 400
    assert response.json == {"400": "JSON data is required"}
