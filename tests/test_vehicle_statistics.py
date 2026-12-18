"""Vehicle statistics tests: in-memory database and mocked Akstovan requests."""

from datetime import date
from unittest.mock import Mock

import pytest
import requests

from app.database import db
from app.models.address import Address
from app.models.person import Person
from app.routes import statistics_routes
from app.services import akstovan_service
from app.services.statistics_service import build_vehicle_statistics


OWNER = "150175-119"
SECOND_OWNER = "111289-409"
THIRD_OWNER = "250501-900"

# The actual two-vehicle response supplied during the X-Road integration test.
VEHICLES = [
    {
        "plate": "AK101", "ownerId": OWNER, "Fuel": "Benzin",
        "status": "REGISTERED", "roadTaxPaid": True, "weight": "1280KG",
        "year": "1-1-2017", "registrationDate": "1-1-2022",
        "make": "Toyota", "model": "Corolla", "color": "Blue",
    },
    {
        "plate": "BK121", "ownerId": OWNER, "Fuel": "Benzin",
        "status": "REGISTERED", "roadTaxPaid": True, "weight": "1620KG",
        "year": "21-9-2019", "registrationDate": "21-10-2022",
        "make": "Toyota", "model": "RAV4", "color": "Silver",
    },
]


@pytest.fixture
def vehicle_app(make_app):
    # Reuse the team's fixture. It creates/drops only an in-memory database.
    return make_app(
        "database", seed=False,
        overrides={
            "XROAD_AKSTOVAN_URL": (
                "http://192.168.9.115:8080/r1/setur/EDU/11/api/api/v1/vehicles"
            ),
            "XROAD_FOLK_CLIENT": "setur/EDU/12/folk",
        },
    )


@pytest.fixture
def vehicle_client(vehicle_app):
    # No simulated staff login: vehicle statistics are public.
    return vehicle_app.test_client()


def add_test_people(application, *personal_ids):
    with application.app_context():
        for index, personal_id in enumerate(personal_ids, 1):
            address = Address(
                country="Faroe Islands", municipality="Tórshavnar kommuna",
                town="Tórshavn", postal_code="100", street="Testvegur",
                house_number=str(index),
            )
            db.session.add(Person(
                personal_id=personal_id, first_name="Test", middle_name="",
                last_name="Person", gender="Female", occupation="",
                date_of_birth=date(2000, 1, 1), place_of_birth="Føroyar",
                address=address,
            ))
        db.session.commit()


def assert_upstream_error(response):
    assert response.status_code == 502
    data = response.get_json()
    assert isinstance(data["error"], str) and data["error"]
    assert "total" not in data
    assert "models" not in data


def test_aggregation_of_supplied_two_vehicle_response():
    result = build_vehicle_statistics(VEHICLES)
    assert result == {
        "total": 2, "models": {"Corolla": 1, "RAV4": 1},
        "fuel_types": {"Benzin": 2}, "brands": {"Toyota": 2},
        "colors": {"Blue": 1, "Silver": 1},
        "manufacture_years": {"2017": 1, "2019": 1},
    }


def test_duplicate_plates_and_unregistered_vehicles_are_not_counted():
    extra = [
        {**VEHICLES[0], "plate": " ak101 ", "model": "Duplicate"},
        {**VEHICLES[0], "plate": "XX999", "status": "UNREGISTERED"},
    ]
    result = build_vehicle_statistics(VEHICLES + extra)
    assert result["total"] == 2
    assert result["models"] == {"Corolla": 1, "RAV4": 1}
    assert sum(result["models"].values()) == result["total"]


@pytest.mark.parametrize("model", [None, "", "   ", 123])
def test_missing_or_invalid_optional_model_is_unknown(model):
    result = build_vehicle_statistics([{**VEHICLES[0], "model": model}])
    assert result["total"] == 1
    assert result["models"] == {"Unknown": 1}


def test_absent_model_is_unknown_and_text_labels_are_trimmed():
    no_model = {**VEHICLES[0]}
    no_model.pop("model")
    result = build_vehicle_statistics([
        no_model, {**VEHICLES[1], "model": " RAV4 "},
    ])
    assert result["models"] == {"Unknown": 1, "RAV4": 1}


def test_empty_vehicle_list_produces_zero_counts():
    result = build_vehicle_statistics([])
    assert result["total"] == 0
    for category in ("models", "fuel_types", "brands", "colors", "manufacture_years"):
        assert result[category] == {}


def test_public_api_retrieves_vehicles_without_login(
    vehicle_app, vehicle_client, monkeypatch
):
    add_test_people(vehicle_app, OWNER)
    getter = Mock(return_value=VEHICLES)
    monkeypatch.setattr(statistics_routes, "get_vehicles", getter)
    with vehicle_client.session_transaction() as session:
        assert not session.get("logged_in")
    response = vehicle_client.get("/api/statistics/vehicles")
    assert response.status_code == 200
    assert response.get_json()["source"] == "Akstovan"
    assert response.get_json()["total"] == 2
    assert response.get_json()["models"] == {"Corolla": 1, "RAV4": 1}
    getter.assert_called_once_with(OWNER)


def test_person_without_cars_is_a_successful_empty_lookup(
    vehicle_app, vehicle_client, monkeypatch
):
    add_test_people(vehicle_app, SECOND_OWNER)
    getter = Mock(return_value=[])
    monkeypatch.setattr(statistics_routes, "get_vehicles", getter)
    response = vehicle_client.get("/api/statistics/vehicles")
    assert response.status_code == 200
    assert response.get_json()["total"] == 0
    assert response.get_json()["models"] == {}
    getter.assert_called_once_with(SECOND_OWNER)


def test_one_owner_has_cars_and_another_has_none(
    vehicle_app, vehicle_client, monkeypatch
):
    add_test_people(vehicle_app, SECOND_OWNER, OWNER)
    getter = Mock(side_effect=lambda pid: VEHICLES if pid == OWNER else [])
    monkeypatch.setattr(statistics_routes, "get_vehicles", getter)
    response = vehicle_client.get("/api/statistics/vehicles")
    assert response.status_code == 200
    data = response.get_json()
    assert data["total"] == 2
    assert data["models"] == {"Corolla": 1, "RAV4": 1}
    assert getter.call_count == 2
    assert {call.args[0] for call in getter.call_args_list} == {OWNER, SECOND_OWNER}


def test_empty_people_database_does_not_contact_akstovan(
    vehicle_client, monkeypatch
):
    getter = Mock()
    monkeypatch.setattr(statistics_routes, "get_vehicles", getter)
    response = vehicle_client.get("/api/statistics/vehicles")
    assert response.status_code == 200
    assert response.get_json()["total"] == 0
    assert response.get_json()["models"] == {}
    getter.assert_not_called()


def test_models_are_combined_across_database_owners(
    vehicle_app, vehicle_client, monkeypatch
):
    add_test_people(vehicle_app, OWNER, SECOND_OWNER)
    extra = {**VEHICLES[0], "plate": "ZZ123", "ownerId": SECOND_OWNER}
    getter = Mock(side_effect=lambda pid: VEHICLES if pid == OWNER else [extra])
    monkeypatch.setattr(statistics_routes, "get_vehicles", getter)
    response = vehicle_client.get("/api/statistics/vehicles")
    assert response.status_code == 200
    data = response.get_json()
    assert data["total"] == 3
    assert data["models"] == {"Corolla": 2, "RAV4": 1}
    assert getter.call_count == 2


def test_duplicate_plate_is_counted_once_across_owner_responses(
    vehicle_app, vehicle_client, monkeypatch
):
    add_test_people(vehicle_app, OWNER, SECOND_OWNER)
    duplicate = {**VEHICLES[0], "plate": " ak101 ", "ownerId": SECOND_OWNER}
    getter = Mock(side_effect=lambda pid: VEHICLES if pid == OWNER else [duplicate])
    monkeypatch.setattr(statistics_routes, "get_vehicles", getter)
    response = vehicle_client.get("/api/statistics/vehicles")
    assert response.status_code == 200
    assert response.get_json()["total"] == 2
    assert response.get_json()["models"] == {"Corolla": 1, "RAV4": 1}


@pytest.mark.parametrize("status", ["REGISTERED", "UNREGISTERED"])
def test_wrong_owner_id_is_rejected_even_for_an_unregistered_vehicle(
    vehicle_app, vehicle_client, monkeypatch, status
):
    add_test_people(vehicle_app, OWNER)
    getter = Mock(return_value=[{
        **VEHICLES[0], "ownerId": SECOND_OWNER, "status": status,
    }])
    monkeypatch.setattr(statistics_routes, "get_vehicles", getter)
    assert_upstream_error(vehicle_client.get("/api/statistics/vehicles"))


@pytest.mark.parametrize("payload", [None, {}, {"plate": "AK101"}, "not a list"])
def test_wrong_upstream_response_shape_is_rejected(
    vehicle_app, vehicle_client, monkeypatch, payload
):
    add_test_people(vehicle_app, OWNER)
    monkeypatch.setattr(statistics_routes, "get_vehicles", Mock(return_value=payload))
    assert_upstream_error(vehicle_client.get("/api/statistics/vehicles"))


@pytest.mark.parametrize("vehicle", [
    None,
    "not an object",
    {**VEHICLES[0], "plate": " "},
    {**VEHICLES[0], "plate": 123},
    {**VEHICLES[0], "ownerId": None},
    {**VEHICLES[0], "status": None},
])
def test_invalid_required_vehicle_information_is_rejected(
    vehicle_app, vehicle_client, monkeypatch, vehicle
):
    add_test_people(vehicle_app, OWNER)
    monkeypatch.setattr(statistics_routes, "get_vehicles", Mock(return_value=[vehicle]))
    assert_upstream_error(vehicle_client.get("/api/statistics/vehicles"))


@pytest.mark.parametrize("status_code", [404, 422, 500])
def test_akstovan_http_errors_are_not_treated_as_no_cars(
    vehicle_app, vehicle_client, monkeypatch, status_code
):
    add_test_people(vehicle_app, OWNER)
    upstream = requests.Response()
    upstream.status_code = status_code
    error = requests.HTTPError(response=upstream)
    monkeypatch.setattr(statistics_routes, "get_vehicles", Mock(side_effect=error))
    assert_upstream_error(vehicle_client.get("/api/statistics/vehicles"))


@pytest.mark.parametrize("error", [
    requests.Timeout("test timeout"),
    requests.ConnectionError("test connection failure"),
    ValueError("test invalid JSON"),
])
def test_network_and_json_errors_return_502(
    vehicle_app, vehicle_client, monkeypatch, error
):
    add_test_people(vehicle_app, OWNER)
    monkeypatch.setattr(statistics_routes, "get_vehicles", Mock(side_effect=error))
    assert_upstream_error(vehicle_client.get("/api/statistics/vehicles"))


def test_failed_later_lookup_does_not_return_partial_statistics(
    vehicle_app, vehicle_client, monkeypatch
):
    add_test_people(vehicle_app, OWNER, THIRD_OWNER)

    def response_for_owner(personal_id):
        if personal_id == OWNER:
            return VEHICLES
        raise requests.Timeout("test timeout")

    getter = Mock(side_effect=response_for_owner)
    monkeypatch.setattr(statistics_routes, "get_vehicles", getter)
    assert_upstream_error(vehicle_client.get("/api/statistics/vehicles"))
    assert getter.call_count == 2


def test_vehicle_page_is_public_and_does_not_fetch_until_requested(
    vehicle_client, monkeypatch
):
    getter = Mock()
    monkeypatch.setattr(statistics_routes, "get_vehicles", getter)
    response = vehicle_client.get("/statistics/akstovan")
    assert response.status_code == 200
    assert b"statistics-form" in response.data
    getter.assert_not_called()


def test_helper_uses_configured_xroad_url_header_and_timeout(
    vehicle_app, monkeypatch
):
    upstream = Mock()
    upstream.json.return_value = VEHICLES
    http_get = Mock(return_value=upstream)
    monkeypatch.setattr(akstovan_service.requests, "get", http_get)
    with vehicle_app.app_context():
        assert akstovan_service.get_vehicles(OWNER) == VEHICLES
    http_get.assert_called_once_with(
        f"{vehicle_app.config['XROAD_AKSTOVAN_URL']}/{OWNER}",
        headers={"X-Road-Client": "setur/EDU/12/folk"}, timeout=10,
    )
    upstream.raise_for_status.assert_called_once_with()
    upstream.json.assert_called_once_with()
