from langchain_chroma import Chroma

from app.agents.embeddings import get_embeddings
from app.core.config import settings


def get_vectorstore() -> Chroma:
    return Chroma(
        collection_name=settings.CHROMA_COLLECTION,
        embedding_function=get_embeddings(),
        host=settings.CHROMA_HOST,
        port=settings.CHROMA_PORT,
    )
