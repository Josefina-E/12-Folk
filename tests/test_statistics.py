
from app.services.statistics_service import build_tax_statistics


def test_build_tax_statistics():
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
        }
    ]

    result = build_tax_statistics(tax_records, 2022)

    assert result["tax_by_year"] == [
        {"year": 2022, "total_tax": 120000},
        {"year": 2023, "total_tax": 90000}
    ]

    assert result["selected_year"] == 2022

    distribution = result["income_distribution"]

    assert distribution[2]["person_count"] == 1
    assert distribution[5]["person_count"] == 1
