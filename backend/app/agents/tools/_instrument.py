"""Per-request tool-call duration tracking via ContextVar.

Usage
-----
Decorate a tool function:

    @tool
    @timed_tool
    async def my_tool(query: str) -> str: ...

After an agent.ainvoke() call, drain the accumulated records:

    records = get_durations()   # list of TimedCall dicts
    reset_durations()
"""

import time
from contextvars import ContextVar
from functools import wraps
from typing import Any, TypedDict


class TimedCall(TypedDict):
    tool_name: str
    input_repr: str
    output_repr: str
    duration_ms: int


_DURATIONS: ContextVar[list[TimedCall]] = ContextVar("tool_durations", default=[])


def get_durations() -> list[TimedCall]:
    return list(_DURATIONS.get())


def reset_durations() -> None:
    _DURATIONS.set([])


def timed_tool(fn: Any) -> Any:
    """Wrap an async tool function to record wall-clock duration."""

    @wraps(fn)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        t0 = time.perf_counter()
        result = await fn(*args, **kwargs)
        duration_ms = int((time.perf_counter() - t0) * 1000)

        # args[0] is the tool input when called as a plain function
        input_repr = str(args[0]) if args else str(kwargs)
        output_repr = str(result)[:500]  # cap to avoid massive logs

        record: TimedCall = {
            "tool_name": fn.__name__,
            "input_repr": input_repr,
            "output_repr": output_repr,
            "duration_ms": duration_ms,
        }
        current = _DURATIONS.get()
        _DURATIONS.set([*current, record])
        return result

    return wrapper
