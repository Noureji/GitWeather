# meteo/api_client.py
import requests
from datetime import date, timedelta

BASE_URL = "https://api.open-meteo.com/v1/forecast"

def get_weather_for_city(lat, lon):
    """
    Récupère les prévisions météo 7 jours pour une ville
    """
    today = date.today()
    end_date = today + timedelta(days=6)

    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,windspeed_10m_max,weathercode",
        "timezone": "auto",
        "start_date": today.isoformat(),
        "end_date": end_date.isoformat()
    }

    try:
        response = requests.get(BASE_URL, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"Erreur API météo: {e}")
        return {}
