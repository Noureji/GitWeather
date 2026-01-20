import json
import requests
from pathlib import Path
from django.conf import settings
from django.core.mail import send_mail
from django.http import JsonResponse
from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from .models import City

# --------------------------
# Dashboard View
# --------------------------
@login_required
def dashboard_view(request):
    """Affiche le dashboard météo pour la ville de l'utilisateur ou par défaut."""
    profile = getattr(request.user, "profile", None)
    city_name = profile.ville if profile and profile.ville else "Fès"

    city = City.objects.filter(name=city_name).first() or City.objects.first()
    if not city:
        return render(request, "dashboard.html", {"error": "Aucune ville disponible."})

    url = "https://api.openweathermap.org/data/2.5/forecast"
    params = {
        "lat": city.lat,
        "lon": city.lon,
        "units": "metric",
        "lang": "fr",
        "appid": settings.OPENWEATHER_API_KEY
    }

    today_weather = {"temp_max": "--", "temp_min": "--", "wind": "--"}
    week_weather = []

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        # météo du jour
        today = data["list"][0]
        today_weather = {
            "temp_max": round(today["main"]["temp_max"]),
            "temp_min": round(today["main"]["temp_min"]),
            "wind": round(today["wind"]["speed"] * 3.6)
        }

        # prévisions 7 jours (tous les 8 tranches de 3h → 24h)
        week_weather = [
            {"date": w["dt_txt"][:10], "temp": round(w["main"]["temp_max"])}
            for w in data["list"][::8][:7]
        ]
    except requests.RequestException:
        pass  # on laisse les valeurs par défaut en cas d'erreur API

    context = {
        "city": city.name,
        "lat": city.lat,
        "lon": city.lon,
        "today_weather": today_weather,
        "week_weather": week_weather
    }
    return render(request, "dashboard.html", context)


# --------------------------
# API : Liste des villes
# --------------------------
@login_required
def cities_json(request):
    """Retourne la liste des villes depuis le fichier JSON."""
    file_path = Path(settings.BASE_DIR) / "morocco_cities.json"
    with open(file_path, encoding="utf-8") as f:
        cities = json.load(f)
    return JsonResponse(cities, safe=False)


# --------------------------
# API : Météo par ville
# --------------------------
@login_required
def weather_api(request, city_id):
    """Retourne la météo pour une ville donnée par son ID."""
    file_path = Path(settings.BASE_DIR) / "morocco_cities.json"
    with open(file_path, encoding="utf-8") as f:
        cities = json.load(f)

    city = next((c for c in cities if c["id"] == city_id), None)
    if not city:
        return JsonResponse({"error": "Ville introuvable"}, status=404)

    try:
        r = requests.get(
            "https://api.openweathermap.org/data/2.5/forecast",
            params={
                "lat": city["lat"],
                "lon": city["lon"],
                "units": "metric",
                "lang": "fr",
                "appid": settings.OPENWEATHER_API_KEY
            },
            timeout=10
        )
        r.raise_for_status()
        data = r.json()

        week = data["list"][::8][:7]
        result = {
            "city": city["name"],
            "temp_max": round(data["list"][0]["main"]["temp_max"]),
            "temp_min": round(data["list"][0]["main"]["temp_min"]),
            "wind": round(data["list"][0]["wind"]["speed"] * 3.6),
            "week": [{"date": w["dt_txt"][:10], "temp": round(w["main"]["temp_max"])} for w in week]
        }
        return JsonResponse(result)
    except requests.RequestException:
        return JsonResponse({"error": "Impossible de récupérer la météo"}, status=500)


# --------------------------
# API : Heatmap météo
# --------------------------
@login_required
def heatmap_weather(request):
    """Retourne les températures actuelles pour les premières villes."""
    file_path = Path(settings.BASE_DIR) / "morocco_cities.json"
    with open(file_path, encoding="utf-8") as f:
        cities = json.load(f)

    data = []
    for city in cities[:20]:  # limite volontaire
        try:
            r = requests.get(
                "https://api.openweathermap.org/data/2.5/weather",
                params={"lat": city["lat"], "lon": city["lon"], "units": "metric", "appid": settings.OPENWEATHER_API_KEY},
                timeout=5
            )
            r.raise_for_status()
            data.append({"lat": city["lat"], "lon": city["lon"], "temp": r.json()["main"]["temp"]})
        except requests.RequestException:
            continue
    return JsonResponse(data, safe=False)


# --------------------------
# Envoi d'email météo
# --------------------------
from django.core.mail import EmailMultiAlternatives
from django.http import JsonResponse
from django.conf import settings

from django.core.mail import EmailMultiAlternatives
from django.shortcuts import render
from django.conf import settings
@login_required
def send_weather_email_view(request):
    """
    Envoie un email météo professionnel à Mr. Kamal et affiche une page de confirmation.
    """
    city_name = request.GET.get("city", "Laayoune")
    temp_max = float(request.GET.get("temp_max", 20))
    temp_min = float(request.GET.get("temp_min", 12))
    wind = float(request.GET.get("wind", 35))

    # Conseil météo
    if temp_max >= 40:
        advice = "🔥 Alerte canicule !"
    elif temp_max >= 30:
        advice = "☀️ Forte chaleur."
    elif temp_max <= 5:
        advice = "❄️ Temps très froid."
    else:
        advice = "🌤️ Temps agréable."
    if wind >= 50:
        advice += "<br>🌬️ Vent fort."

    # Sujet et contenu HTML
    subject = f"[GitWeather] Météo du jour à {city_name}"
    html_content = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; color: #333; }}
            .container {{ max-width: 600px; margin: auto; padding: 20px; border-radius: 10px; background-color: #f9f9f9; text-align:center; }}
            h2 {{ color: #1D4ED8; }}
            .data {{ margin: 10px 0; }}
            .advice {{ margin-top: 15px; padding: 10px; background-color: #e0f2fe; border-radius: 5px; }}
            .footer {{ margin-top: 20px; font-size: 12px; color: #666; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h2>🌦️ Météo du jour - {city_name}</h2>
            <div class="data">🌡️ Température Max : <strong>{temp_max}°C</strong></div>
            <div class="data">❄️ Température Min : <strong>{temp_min}°C</strong></div>
            <div class="data">🌬️ Vent : <strong>{wind} km/h</strong></div>
            <div class="advice">Conseil : <br>{advice}</div>
            <div class="footer">Envoyé par GitWeather - Votre dashboard météo du Maroc by :erraji</div>
        </div>
    </body>
    </html>
    """

    # Envoi email
    email = EmailMultiAlternatives(
        subject=subject,
        body=f"Météo du jour à {city_name} : {temp_max}°C max, {temp_min}°C min, vent {wind} km/h. Conseil : {advice.replace('<br>',' ')}",
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=["mouradilyas003@gmail.com"]
    )
    email.attach_alternative(html_content, "text/html")
    email.send(fail_silently=False)

    # Afficher une page de confirmation à l'utilisateur
    context = {
        "city": city_name,
        "temp_max": temp_max,
        "temp_min": temp_min,
        "wind": wind,
        "advice": advice,
        "email": "mouradilyas003@gmail.com"
    }
    return render(request, "email_sent.html", context)

# --------------------------
# Vue carte météo
# --------------------------
def map_view(request):
    """Affiche la carte avec les températures actuelles des villes."""
    file_path = Path(settings.BASE_DIR) / "morocco_cities.json"
    with open(file_path, encoding="utf-8") as f:
        cities = json.load(f)

    result = []
    for city in cities[:20]:
        try:
            r = requests.get(
                "https://api.openweathermap.org/data/2.5/weather",
                params={
                    "lat": city["lat"],
                    "lon": city["lon"],
                    "units": "metric",
                    "lang": "fr",
                    "appid": settings.OPENWEATHER_API_KEY
                },
                timeout=5
            )
            r.raise_for_status()
            data = r.json()
            result.append({
                "name": city["name"],
                "lat": city["lat"],
                "lon": city["lon"],
                "temp": round(data["main"]["temp"]),
                "desc": data["weather"][0]["description"],
                "icon": data["weather"][0]["icon"]
            })
        except requests.RequestException:
            continue

    return render(request, "map.html", {"cities": result})
