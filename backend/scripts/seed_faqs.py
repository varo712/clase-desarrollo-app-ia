"""Seed the ChromaDB tourism FAQ collection.

Idempotent: deletes and recreates all documents based on their 'id' metadata key.

Run:
    cd backend && uv run python -m scripts.seed_faqs
"""

import asyncio
import json
from pathlib import Path

from langchain_core.documents import Document

from app.agents.vectorstore import get_vectorstore

DATA_FILE = Path(__file__).parent.parent / "data" / "faqs.jsonl"


async def main() -> None:
    vs = get_vectorstore()

    # Load corpus
    docs = []
    with DATA_FILE.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            entry = json.loads(line)
            docs.append(
                Document(
                    page_content=entry["text"],
                    metadata={"id": entry["id"], "source": entry["source"]},
                )
            )

    # Delete existing documents by ID so the seed is idempotent
    existing_ids = [d.metadata["id"] for d in docs]
    try:
        vs._collection.delete(ids=existing_ids)
    except Exception:
        pass  # Collection may be empty on first run

    # Add all documents
    await vs.aadd_documents(docs, ids=existing_ids)
    print(f"Seeded {len(docs)} FAQ documents into collection '{vs._collection.name}'.")


if __name__ == "__main__":
    asyncio.run(main())
