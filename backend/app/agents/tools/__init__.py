"""Travel agent tool registry.

Import order matters: each module registers its tool via the @tool decorator.
ALL_TOOLS is the canonical list passed to create_agent().
"""

from app.agents.tools.faq import faq_vector_search
from app.agents.tools.travel import travel_search
from app.agents.tools.weather import weather_search
from app.agents.tools.web import web_search

ALL_TOOLS = [weather_search, web_search, travel_search, faq_vector_search]

__all__ = ["ALL_TOOLS", "weather_search", "web_search", "travel_search", "faq_vector_search"]
