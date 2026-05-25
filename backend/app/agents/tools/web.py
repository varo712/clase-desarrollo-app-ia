"""Web search tool — Tavily (requires TAVILY_API_KEY)."""

import json

from langchain_core.tools import tool

from app.agents.tools._instrument import timed_tool
from app.core.config import settings


@tool
@timed_tool
async def web_search(query: str) -> str:
    """Realiza una búsqueda en internet sobre cualquier tema turístico o de viajes.

    Usa esta herramienta cuando el usuario pregunte sobre:
    - Noticias, eventos o festividades actuales en un destino
    - Información que puede haber cambiado recientemente
    - Temas generales no cubiertos por las otras herramientas
    """
    if not settings.TAVILY_API_KEY:
        return json.dumps(
            {"error": "Búsqueda web no disponible: configura TAVILY_API_KEY en .env"},
            ensure_ascii=False,
        )

    # Import here to avoid loading at startup when the key is not configured
    from langchain_tavily import TavilySearch

    search = TavilySearch(
        tavily_api_key=settings.TAVILY_API_KEY,
        max_results=5,
        topic="general",
    )
    raw = await search.ainvoke(query)

    # Normalize to a compact list for the agent context window
    raw_results = raw.get("results", []) if isinstance(raw, dict) else []

    results = []
    for item in raw_results:
        results.append(
            {
                "titulo": item.get("title", ""),
                "url": item.get("url", ""),
                "resumen": item.get("content", ""),
            }
        )

    return json.dumps(results, ensure_ascii=False)
