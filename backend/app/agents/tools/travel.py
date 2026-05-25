"""Travel search tool — Google Flights via SerpAPI.

Requires SERPAPI_API_KEY (100 free searches/month).
Register at https://serpapi.com
"""

import json

import httpx
from langchain_core.tools import tool

from app.agents.tools._instrument import timed_tool
from app.core.config import settings

_SERPAPI_BASE = "https://serpapi.com/search.json"


def _format_duration(minutes: int | None) -> str:
    if not minutes:
        return "desconocido"
    h, m = divmod(minutes, 60)
    return f"{h}h {m}m" if h else f"{m}m"


@tool
@timed_tool
async def travel_search(origin: str, destination: str, departure_date: str, adults: int = 1) -> str:
    """Busca ofertas de vuelos entre dos ciudades usando códigos IATA (ej: MAD, BCN, FCO).

    Parámetros:
    - origin: código IATA del aeropuerto de origen (3 letras, ej: MAD)
    - destination: código IATA del destino (3 letras, ej: FCO)
    - departure_date: fecha en formato YYYY-MM-DD
    - adults: número de pasajeros adultos (por defecto 1)

    Usa esta herramienta cuando el usuario pregunte por vuelos, precios de billetes de avión
    o disponibilidad de viajes entre dos destinos.
    """
    if not settings.SERPAPI_API_KEY:
        return json.dumps(
            {"error": "Búsqueda de vuelos no disponible: configura SERPAPI_API_KEY en .env"},
            ensure_ascii=False,
        )

    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            _SERPAPI_BASE,
            params={
                "engine": "google_flights",
                "departure_id": origin.upper(),
                "arrival_id": destination.upper(),
                "outbound_date": departure_date,
                "adults": adults,
                "currency": "EUR",
                "hl": "es",
                "type": "2",  # one-way
                "api_key": settings.SERPAPI_API_KEY,
            },
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()

        flights = []
        for group in ("best_flights", "other_flights"):
            for offer in data.get(group, [])[:5]:
                legs = offer.get("flights", [])
                if not legs:
                    continue
                first = legs[0]
                departure = first.get("departure_airport", {})
                arrival = legs[-1].get("arrival_airport", {})
                airline = first.get("airline", "")
                flights.append(
                    {
                        "precio_eur": offer.get("price"),
                        "aerolinea": airline,
                        "duracion": _format_duration(offer.get("total_duration")),
                        "escalas": len(legs) - 1,
                        "salida": departure.get("time", ""),
                        "llegada": arrival.get("time", ""),
                    }
                )
            if flights:
                break

        return json.dumps(
            {
                "origen": origin.upper(),
                "destino": destination.upper(),
                "fecha": departure_date,
                "vuelos": flights[:5],
            },
            ensure_ascii=False,
        )
