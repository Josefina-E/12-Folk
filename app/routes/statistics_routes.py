from flask import Blueprint, jsonify

statistics_bp = Blueprint("statistics", __name__)


@statistics_bp.route("/api/statistics/status", methods=["GET"])
def statistics_status():
    return jsonify({
        "message": "Statistics API is working"
    }), 200

@statistics_bp.route("/api/statistics/vehicles", methods=["GET"])
def vehicle_statistics():
    return jsonify({
        "source": "demo",
        "period": "2026",
        "fuel_types": {
            "Diesel": 120,
            "Petrol": 150,
            "Electric": 80,
            "Hybrid": 45
        },
        "total": 395
    }), 200

@statistics_bp.route("/api/statistics/tax", methods=["GET"])
def tax_statistics():
    return jsonify({
        "source": "demo",
        "period": "2026",
        "currency": "DKK",
        "average_income": 320000,
        "total_income": 15000000,
        "total_tax": 4500000
    }), 200