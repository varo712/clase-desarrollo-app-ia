"""Smoke-test the travel agent end-to-end (no HTTP server needed).

Run:
    cd backend && USE_MOCKS=false uv run python -m scripts.smoke_agent
"""

import asyncio

from langchain_core.messages import HumanMessage

from app.agents.checkpointer import get_checkpointer
from app.agents.travel_agent import build_agent

PROMPTS = [
    ("faq", "¿Cuánto cuesta la entrada a la Alhambra y cuándo abre?"),
    ("weather", "¿Qué tiempo hace en Sevilla hoy?"),
    ("travel", "Busca vuelos de MAD a FCO para el 2026-07-15"),
    ("web", "¿Hay algún festival importante en Valencia en julio de 2026?"),
    ("memory", "¿Y si voy a Lisboa en vez de Roma?"),
]


async def main() -> None:
    async with get_checkpointer() as saver:
        agent = build_agent(saver)
        thread_id = "smoke-test-session"
        config = {"configurable": {"thread_id": thread_id}}

        for label, prompt in PROMPTS:
            print(f"\n{'=' * 60}")
            print(f"[{label.upper()}] {prompt}")
            print("=" * 60)
            result = await agent.ainvoke(
                {"messages": [HumanMessage(content=prompt)]},
                config=config,
            )
            for msg in result["messages"]:
                kind = msg.__class__.__name__
                if hasattr(msg, "content") and msg.content and kind == "AIMessage":
                    print(f"\n🤖 {msg.content}")
                elif kind == "ToolMessage":
                    print(f"  🔧 [{msg.name}] → {str(msg.content)[:150]}…")


if __name__ == "__main__":
    asyncio.run(main())
