import requests

from flask import current_app


def get_vehicle_statistics(params=None):
    url = current_app.config["XROAD_AKSTOVAN_URL"]

    headers = {
        "X-Road-Client": current_app.config["XROAD_FOLK_CLIENT"]
    }

    response = requests.get(
        url,
        headers=headers,
        params=params,
        timeout=10
    )

    response.raise_for_status()

    return response.json()