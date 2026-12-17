import requests

from flask import current_app

def get_tax_statistics(personal_id, from_year, to_year):
    base_url = current_app.config["XROAD_TAKS_URL"]
    url = f"{base_url.rstrip('/')}/{personal_id}"

    headers = {
        "X-Road-Client": current_app.config["XROAD_FOLK_CLIENT"]
    }

    params = {
        "fromYear": from_year,
        "toYear": to_year
    }

    response = requests.get(
        url,
        headers=headers,
        params=params,
        timeout=10
    )

    response.raise_for_status()

    return response.json()