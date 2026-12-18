
def build_tax_statistics(tax_records, selected_year):
    """
    Aggregate tax data from TAKS.

    tax_records is a list of dictionaries containing:
    pTal, year, annualIncome and annualTax.
    """

    # 1. Calculate total tax for each year
    tax_by_year = {}

    for record in tax_records:
        year = record["year"]
        annual_tax = record["annualTax"]

        tax_by_year[year] = tax_by_year.get(year, 0) + annual_tax

    # 2. Create income distribution for the selected year
    income_bands = [
        {"label": "0–49.999 kr.", "min": 0, "max": 50000, "count": 0},
        {"label": "50.000–99.999 kr.", "min": 50000, "max": 100000, "count": 0},
        {"label": "100.000–149.999 kr.", "min": 100000, "max": 150000, "count": 0},
        {"label": "150.000–199.999 kr.", "min": 150000, "max": 200000, "count": 0},
        {"label": "200.000–249.999 kr.", "min": 200000, "max": 250000, "count": 0},
        {"label": "250.000–299.999 kr.", "min": 250000, "max": 300000, "count": 0},
        {"label": "300.000–349.999 kr.", "min": 300000, "max": 350000, "count": 0},
        {"label": "350.000–399.999 kr.", "min": 350000, "max": 400000, "count": 0},
        {"label": "400.000–449.999 kr.", "min": 400000, "max": 450000, "count": 0},
        {"label": "450.000–499.999 kr.", "min": 450000, "max": 500000, "count": 0},
        {"label": "500.000–549.999 kr.", "min": 500000, "max": 550000, "count": 0},
        {"label": "550.000–599.999 kr.", "min": 550000, "max": 600000, "count": 0},
        {"label": "600.000–649.999 kr.", "min": 600000, "max": 650000, "count": 0},
        {"label": "650.000–699.999 kr.", "min": 650000, "max": 700000, "count": 0},
        {"label": "700.000–749.999 kr.", "min": 700000, "max": 750000, "count": 0},
        {"label": "750.000–799.999 kr.", "min": 750000, "max": 800000, "count": 0},
        {"label": "800.000–849.999 kr.", "min": 800000, "max": 850000, "count": 0},
        {"label": "850.000–899.999 kr.", "min": 850000, "max": 900000, "count": 0},
        {"label": "900.000–949.999 kr.", "min": 900000, "max": 950000, "count": 0},
        {"label": "950.000–999.999 kr.", "min": 950000, "max": 1000000, "count": 0},
        {"label": "1.000.000 kr. og hægri", "min": 1000000, "max": None, "count": 0},
    ]

    for record in tax_records:
        if record["year"] != selected_year:
            continue

        income = record["annualIncome"]

        for band in income_bands:
            if income >= band["min"] and (
                band["max"] is None or income < band["max"]
            ):
                band["count"] += 1
                break

    return {
        "tax_by_year": [
            {"year": year, "total_tax": total}
            for year, total in sorted(tax_by_year.items())
        ],
        "income_distribution": [
            {"income_band": band["label"], "person_count": band["count"]}
            for band in income_bands
        ],
        "selected_year": selected_year
    }


def build_vehicle_statistics(vehicles):
    """Count distinct registered vehicles and preserve existing categories."""
    if not isinstance(vehicles, list):
        raise ValueError("Vehicle data must be a list")

    models = {}
    fuel_types = {}
    brands = {}
    colors = {}
    manufacture_years = {}
    seen_plates = set()

    categories = {
        "model": models,
        "Fuel": fuel_types,
        "make": brands,
        "color": colors,
    }

    for vehicle in vehicles:
        if not isinstance(vehicle, dict):
            raise ValueError("Each vehicle must be a JSON object")

        plate = vehicle.get("plate")
        status = vehicle.get("status")

        if not isinstance(plate, str) or not plate.strip():
            raise ValueError("Vehicle plate is missing or invalid")
        if not isinstance(status, str):
            raise ValueError("Vehicle status is missing or invalid")

        if status != "REGISTERED":
            continue

        plate = plate.strip().upper()
        if plate in seen_plates:
            continue
        seen_plates.add(plate)

        for field, counts in categories.items():
            value = vehicle.get(field)
            label = value.strip() if isinstance(value, str) else "Unknown"
            label = label or "Unknown"
            counts[label] = counts.get(label, 0) + 1

        vehicle_date = vehicle.get("year")
        if isinstance(vehicle_date, str) and vehicle_date.strip():
            manufacture_year = vehicle_date.strip().split("-")[-1]
        else:
            manufacture_year = "Unknown"
        manufacture_years[manufacture_year] = (
            manufacture_years.get(manufacture_year, 0) + 1
        )

    return {
        "total": len(seen_plates),
        "models": models,
        "fuel_types": fuel_types,
        "brands": brands,
        "colors": colors,
        "manufacture_years": manufacture_years,
    }
