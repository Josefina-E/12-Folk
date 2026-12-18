import requests

from flask import Blueprint, jsonify, request

from app.models.person import Person
from app.services.akstovan_service import get_vehicles
from app.services.statistics_service import (
    build_tax_statistics,
    build_vehicle_statistics
)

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
    vehicles = []

    persons = Person.query.all()

    try:
        for person in persons:
            result = get_vehicles(person.personal_id)

            # Akstovan can return one vehicle or a list of vehicles
            if isinstance(result, list):
                vehicles.extend(result)
            elif isinstance(result, dict):
                vehicles.append(result)

    except requests.RequestException:
        return jsonify({
            "error": "Could not retrieve vehicle data from Akstovan"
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
