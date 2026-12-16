def valid_person_data(personal_id):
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

def test_get_address_history(client):
    client.post(
        "/api/persons",
        json=valid_person_data("030190-009")
    )

    second_address = {
        "country": "Faroe Islands",
        "town": "Klaksvik",
        "street": "Nyggjagota",
        "house_number": "5",
        "postal_code": "700",
        "municipality": "Klaksvik"
    }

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
    assert history_response.json[0]["old_address"]["street"] == "Testargøta"
    assert history_response.json[0]["new_address"]["street"] == "Nyggjagota"



def test_get_empty_address_history(client):
    client.post(
        "/api/persons",
        json=valid_person_data("040190-007")
    )

    response = client.get(
        "/api/persons/040190-007/address-history"
    )

    assert response.status_code == 200
    assert response.json == []
