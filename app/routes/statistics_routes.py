import requests

from flask import Blueprint, jsonify, request

from app.models.person import Person
from app.services.akstovan_service import get_vehicles
from app.services.statistics_service import (
    build_tax_statistics,
    build_vehicle_statistics
)
from app.security.auth import api_login_required

statistics_bp = Blueprint("statistics", __name__)


@statistics_bp.route("/api/statistics/status", methods=["GET"])
def statistics_status():
    return jsonify({
        "message": "Statistics API is working"
    }), 200

@statistics_bp.route("/api/statistics/vehicles/test", methods=["GET"])
def vehicle_statistics_test():
    result = build_vehicle_statistics([])

    return jsonify({
        "source": "Akstovan",
        **result
    }), 200

@statistics_bp.route("/api/statistics/vehicles", methods=["GET"])
def vehicle_statistics():
    personal_ids = (
        Person.query.with_entities(Person.personal_id)
        .distinct()
        .order_by(Person.personal_id)
        .all()
    )
    vehicles = []

    for (personal_id,) in personal_ids:
        try:
            owner_vehicles = get_vehicles(personal_id)

            if not isinstance(owner_vehicles, list):
                raise ValueError("Akstovan must return a JSON list")

            for vehicle in owner_vehicles:
                if not isinstance(vehicle, dict):
                    raise ValueError("Each vehicle must be a JSON object")

                plate = vehicle.get("plate")
                owner_id = vehicle.get("ownerId")
                status = vehicle.get("status")

                if not isinstance(plate, str) or not plate.strip():
                    raise ValueError("Vehicle plate is missing or invalid")
                if not isinstance(owner_id, str) or owner_id != personal_id:
                    raise ValueError("Vehicle ownerId does not match the request")
                if not isinstance(status, str):
                    raise ValueError("Vehicle status is missing or invalid")

            vehicles.extend(owner_vehicles)

        except requests.RequestException:
            return jsonify({
                "error": (
                    "Could not retrieve vehicle data from Akstovan "
                    f"for {personal_id}"
                )
            }), 502
        except ValueError:
            return jsonify({
                "error": (
                    "Akstovan returned invalid vehicle data "
                    f"for {personal_id}"
                )
            }), 502

    result = build_vehicle_statistics(vehicles)

    return jsonify({
        "source": "Akstovan",
        **result
    }), 200


@statistics_bp.route("/api/statistics/tax", methods=["GET"])
def tax_statistics():
    tax_records = [
        {
            "pTal": "TEST-001",
            "year": 2022,
            "annualIncome": 280000,
            "annualTax": 84000
        },
        {
            "pTal": "TEST-002",
            "year": 2022,
            "annualIncome": 120000,
            "annualTax": 36000
        },
        {
            "pTal": "TEST-001",
            "year": 2023,
            "annualIncome": 300000,
            "annualTax": 90000
        },
        {
            "pTal": "TEST-002",
            "year": 2023,
            "annualIncome": 180000,
            "annualTax": 54000
        },
        {
            "pTal": "TEST-001",
            "year": 2024,
            "annualIncome": 320000,
            "annualTax": 96000
        }
    ]

    selected_year = request.args.get("year", default=2023, type=int)

    result = build_tax_statistics(tax_records, selected_year)

    return jsonify({
        "source": "demo",
        "currency": "DKK",
        **result
    }), 200
