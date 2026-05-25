"""FAQ vector search tool — RAG against the ChromaDB tourism knowledge base."""

import json

from langchain_core.tools import tool

from app.agents.tools._instrument import timed_tool
from app.agents.vectorstore import get_vectorstore
from app.core.config import settings


@tool
@timed_tool
async def faq_vector_search(query: str) -> str:
    """Busca información sobre monumentos, museos y destinos turísticos en la base de conocimiento.

    Usa esta herramienta cuando el usuario pregunte sobre:
    - Horarios, precios de entrada o características de monumentos y museos
    - Historia o descripción de lugares turísticos de España
    - Consejos prácticos sobre destinos turísticos específicos
    """
    vs = get_vectorstore()
    docs = await vs.asimilarity_search(query, k=settings.RAG_TOP_K)
    results = [
        {"text": doc.page_content, "source": doc.metadata.get("source", ""), "score": None}
        for doc in docs
    ]
    return json.dumps(results, ensure_ascii=False)
