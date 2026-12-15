def test_get_address_history(client):
    client.post("/api/persons", json={
        "personal_id": "030190-009",
        "first_name": "Anna",
        "last_name": "Petersen"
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
        "/api/persons/030190-009/address",
        json=first_address
    )

    update_response = client.put(
        "/api/persons/030190-009/address",
        json=second_address
    )

    assert update_response.status_code == 200

    history_response = client.get(
        "/api/persons/030190-009/address-history"
    )

    assert history_response.status_code == 200
    assert len(history_response.json) == 1
    assert history_response.json[0]["old_address"]["street"] == "Testargota"
    assert history_response.json[0]["new_address"]["street"] == "Nyggjagota"

def test_get_empty_address_history(client):
    # Create person without changing address
    client.post("/api/persons", json={
        "personal_id": "040190-007",
        "first_name": "Peter",
        "last_name": "Larsen"
    })

    response = client.get(
        "/api/persons/040190-007/address-history"
    )

    assert response.status_code == 200
    assert response.json == []
