"""Weather search tool — Open-Meteo API (no API key required)."""

import json

import httpx
from langchain_core.tools import tool

from app.agents.tools._instrument import timed_tool

# WMO weather interpretation codes → human-readable condition (Spanish)
_WMO_CODES: dict[int, str] = {
    0: "despejado",
    1: "principalmente despejado",
    2: "parcialmente nublado",
    3: "nublado",
    45: "niebla",
    48: "niebla con escarcha",
    51: "llovizna ligera",
    53: "llovizna moderada",
    55: "llovizna intensa",
    61: "lluvia ligera",
    63: "lluvia moderada",
    65: "lluvia intensa",
    71: "nieve ligera",
    73: "nieve moderada",
    75: "nieve intensa",
    80: "chubascos ligeros",
    81: "chubascos moderados",
    82: "chubascos intensos",
    95: "tormenta",
    96: "tormenta con granizo ligero",
    99: "tormenta con granizo intenso",
}


@tool
@timed_tool
async def weather_search(city: str) -> str:
    """Consulta el tiempo atmosférico actual y la previsión de 3 días para una ciudad.

    Usa esta herramienta cuando el usuario pregunte sobre el clima, temperatura,
    lluvia, viento u otras condiciones meteorológicas de una ciudad o destino.
    """
    async with httpx.AsyncClient(timeout=10) as client:
        # 1. Geocode city name
        geo_resp = await client.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1, "language": "es", "format": "json"},
        )
        geo_resp.raise_for_status()
        geo_data = geo_resp.json()

        if not geo_data.get("results"):
            return json.dumps({"error": f"Ciudad no encontrada: {city}"}, ensure_ascii=False)

        location = geo_data["results"][0]
        lat, lon = location["latitude"], location["longitude"]
        city_name = location.get("name", city)
        country = location.get("country", "")

        # 2. Fetch current + 3-day forecast
        forecast_resp = await client.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
                "daily": "temperature_2m_max,temperature_2m_min,weather_code,precipitation_sum",
                "forecast_days": 3,
                "timezone": "auto",
            },
        )
        forecast_resp.raise_for_status()
        data = forecast_resp.json()

        current = data["current"]
        daily = data["daily"]

        forecast = [
            {
                "fecha": daily["time"][i],
                "max_c": daily["temperature_2m_max"][i],
                "min_c": daily["temperature_2m_min"][i],
                "condicion": _WMO_CODES.get(daily["weather_code"][i], "desconocido"),
                "precipitacion_mm": daily["precipitation_sum"][i],
            }
            for i in range(len(daily["time"]))
        ]

        result = {
            "ciudad": f"{city_name}, {country}",
            "actual": {
                "temperatura_c": current["temperature_2m"],
                "humedad_pct": current["relative_humidity_2m"],
                "viento_kmh": current["wind_speed_10m"],
                "condicion": _WMO_CODES.get(current["weather_code"], "desconocido"),
            },
            "prevision_3_dias": forecast,
        }
        return json.dumps(result, ensure_ascii=False)
