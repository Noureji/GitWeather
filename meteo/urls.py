from django.urls import path
from .views import (
    dashboard_view,
    cities_json,
    weather_api,
    heatmap_weather,
    send_weather_email_view,
    map_view
)

urlpatterns = [
    path("dashboard/", dashboard_view, name="dashboard"),
    path("api/cities/", cities_json, name="cities_json"),
    path("api/weather/<int:city_id>/", weather_api, name="city_weather"),
    path("api/heatmap/", heatmap_weather, name="heatmap_weather"),
    path("send/", send_weather_email_view, name="send_weather_email"),
    path("map/", map_view, name="map"),
]
