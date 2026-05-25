"""Real chat service — invokes the LangGraph travel agent."""

import uuid
from datetime import datetime, timezone

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from app.agents.tools._instrument import get_durations, reset_durations
from app.agents.travel_agent import build_agent
from app.core.config import settings
from app.schemas.chat import (
    ChatMessageRequest,
    ChatMessageResponse,
    ChatMessageResponseWrapper,
    ChatSessionResponse,
    ToolCallSchema,
)


def _langfuse_handler():
    """Return a configured Langfuse CallbackHandler, or None if not configured.

    Langfuse v3 uses a singleton initialized with explicit credentials.
    session_id and tags are passed per-request via ainvoke metadata, not here.
    """
    if not (settings.LANGFUSE_PUBLIC_KEY and settings.LANGFUSE_SECRET_KEY):
        return None
    from langfuse import Langfuse  # lazy import — only when Langfuse is configured
    from langfuse.langchain import CallbackHandler

    Langfuse(
        public_key=settings.LANGFUSE_PUBLIC_KEY,
        secret_key=settings.LANGFUSE_SECRET_KEY,
        base_url=settings.LANGFUSE_BASE_URL,
    )
    return CallbackHandler()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _extract_tool_calls(messages: list) -> list[ToolCallSchema]:
    """Build ToolCallSchema list from the timed_tool ContextVar records."""
    records = get_durations()
    return [
        ToolCallSchema(
            tool_name=r["tool_name"],
            input=r["input_repr"],
            output=r["output_repr"],
            duration_ms=r["duration_ms"],
        )
        for r in records
    ]


def _messages_to_responses(messages: list) -> list[ChatMessageResponse]:
    """Convert a LangGraph message list to ChatMessageResponse objects.

    Pairs AIMessages with any ToolMessages that precede them to reconstruct
    tool_calls for historical display (duration_ms is 0 for historical turns).
    """
    result: list[ChatMessageResponse] = []
    pending_tool_calls: list[ToolCallSchema] = []

    for msg in messages:
        if isinstance(msg, HumanMessage):
            if pending_tool_calls:
                pending_tool_calls = []
            result.append(
                ChatMessageResponse(
                    id=str(msg.id or uuid.uuid4()),
                    role="user",
                    content=str(msg.content),
                    tool_calls=[],
                    created_at=_now(),
                )
            )

        elif isinstance(msg, ToolMessage):
            # Accumulate tool outputs until the next AIMessage
            pending_tool_calls.append(
                ToolCallSchema(
                    tool_name=msg.name or "tool",
                    input="",
                    output=str(msg.content)[:500],
                    duration_ms=0,
                )
            )

        elif isinstance(msg, AIMessage):
            tool_calls = list(pending_tool_calls)
            pending_tool_calls = []
            # Only emit messages that have text content (skip pure tool-call turns)
            if msg.content:
                result.append(
                    ChatMessageResponse(
                        id=str(msg.id or uuid.uuid4()),
                        role="assistant",
                        content=str(msg.content),
                        tool_calls=tool_calls,
                        created_at=_now(),
                    )
                )

    return result


async def process_message(request: ChatMessageRequest, checkpointer) -> ChatMessageResponseWrapper:
    session_id = request.session_id or str(uuid.uuid4())

    handler = _langfuse_handler()
    config = {
        "configurable": {"thread_id": session_id},
        "callbacks": [handler] if handler else [],
        "metadata": {
            "langfuse_session_id": session_id,
            "langfuse_tags": ["chat"],
        },
    }

    reset_durations()
    agent = build_agent(checkpointer)
    result = await agent.ainvoke(
        {"messages": [HumanMessage(content=request.content)]},
        config=config,
    )

    tool_calls = _extract_tool_calls(result["messages"])

    # The last AIMessage with content is the assistant reply
    assistant_msg: ChatMessageResponse | None = None
    for msg in reversed(result["messages"]):
        if isinstance(msg, AIMessage) and msg.content:
            assistant_msg = ChatMessageResponse(
                id=str(msg.id or uuid.uuid4()),
                role="assistant",
                content=str(msg.content),
                tool_calls=tool_calls,
                created_at=_now(),
            )
            break

    if assistant_msg is None:
        assistant_msg = ChatMessageResponse(
            id=str(uuid.uuid4()),
            role="assistant",
            content="Lo siento, no pude generar una respuesta.",
            tool_calls=[],
            created_at=_now(),
        )

    return ChatMessageResponseWrapper(session_id=session_id, message=assistant_msg)


async def get_session(session_id: str, checkpointer) -> ChatSessionResponse | None:
    config = {"configurable": {"thread_id": session_id}}
    state = await checkpointer.aget(config)
    if state is None:
        return None

    messages = state.values.get("messages", [])
    return ChatSessionResponse(
        id=session_id,
        messages=_messages_to_responses(messages),
        created_at=_now(),
    )
