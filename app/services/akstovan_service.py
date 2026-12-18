import requests
from flask import current_app

def get_vehicles(personal_id):
    base_url = current_app.config["XROAD_AKSTOVAN_URL"]

    url = f"{base_url.rstrip('/')}/{personal_id}"

    headers = {
        "X-Road-Client": current_app.config["XROAD_FOLK_CLIENT"]
    }

    response = requests.get(
        url,
        headers=headers,
        timeout=10
    )

    response.raise_for_status()

    return response.json()