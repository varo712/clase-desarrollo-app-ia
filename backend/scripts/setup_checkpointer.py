"""One-time setup script: creates LangGraph checkpoint tables in PostgreSQL.

Run once after `alembic upgrade head`:
    cd backend && uv run python -m scripts.setup_checkpointer
"""

import asyncio

from app.agents.checkpointer import get_checkpointer


async def main() -> None:
    async with get_checkpointer() as saver:
        await saver.setup()
    print("Checkpointer tables created (or already exist).")


if __name__ == "__main__":
    asyncio.run(main())
