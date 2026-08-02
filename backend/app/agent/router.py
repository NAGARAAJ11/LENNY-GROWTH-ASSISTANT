"""
Agent Router — Intent classification and skill dispatch.

Classifies user messages into skill categories and routes
to the appropriate skill handler.
"""

import logging
import re
from typing import AsyncGenerator

from app.llm.provider import get_llm_provider
from app.agent.skills.qa_skill import qa_skill
from app.agent.skills.ship30_skill import ship30_skill
from app.agent.skills.artifact_skill import artifact_skill

logger = logging.getLogger(__name__)

# ── Intent Classification ───────────────────────────────────────────

SHIP30_KEYWORDS = [
    "ship30", "ship 30", "atomic essay", "write an essay",
    "write me an essay", "essay about", "essay on",
    "write a post", "write a thread", "linkedin post",
    "newsletter", "blog post about",
]

ARTIFACT_KEYWORDS = [
    "create artifact", "generate html", "build a component",
    "make a component", "create a page", "html page",
    "generate code", "write code for", "create a website",
    "build me a", "design a ui", "make me a ui", "create a dashboard",
    "generate a chart", "build a form", "create a landing",
    "run the html", "run html", "render html", "show html",
    "display html", "render the html", "render code", "run code",
    "make html", "build html", "ui component", "landing page",
    "dashboard component", "create ui", "design ui",
]


OUT_OF_SCOPE_KEYWORDS = [
    "recipe", "recipes", "how to cook", "cook a", "ingredients for", "baking", "biryani",
    "medical advice", "diagnose", "symptoms of", "prescription", "doctor",
    "astrology", "horoscope", "zodiac", "sports score", "ipl match", "nba match",
    "movie review", "weather in", "forecast for", "relationship advice", "dating advice",
]


def is_out_of_scope(message: str) -> bool:
    """Check if message is explicitly out of scope."""
    lower = message.lower().strip()
    return any(kw in lower for kw in OUT_OF_SCOPE_KEYWORDS)


def classify_intent(message: str) -> str:
    """
    Classify user message intent using keyword matching.
    Returns: 'out_of_scope' | 'ship30' | 'artifact' | 'qa'
    """
    if is_out_of_scope(message):
        return "out_of_scope"

    lower = message.lower().strip()

    # Check Ship30 keywords
    for kw in SHIP30_KEYWORDS:
        if kw in lower:
            return "ship30"

    # Check Artifact keywords
    for kw in ARTIFACT_KEYWORDS:
        if kw in lower:
            return "artifact"

    # Default to Q&A (RAG)
    return "qa"


# ── Skill Dispatch ──────────────────────────────────────────────────

async def route_message(
    user_message: str,
    conversation_history: list[dict],
) -> AsyncGenerator[dict, None]:
    """
    Route a user message to the appropriate skill and stream results.

    Yields event dicts:
      {"type": "token", "content": "..."}
      {"type": "artifact", "artifact": {...}}
      {"type": "sources", "sources": [...]}
      {"type": "done"}
    """
    try:
        intent = classify_intent(user_message)
        logger.info(f"Intent classified as: {intent}")

        provider = get_llm_provider()

        if intent == "out_of_scope":
            yield {
                "type": "token",
                "content": "I am specialized exclusively as **The Lenny Growth Assistant**, focused on product management, growth strategy, and startup insights. I cannot assist with this topic, but feel free to ask me anything about product strategy, growth metrics, or startup frameworks!",
            }
        elif intent == "ship30":
            async for event in ship30_skill(
                user_message, conversation_history, provider
            ):
                yield event
        elif intent == "artifact":
            async for event in artifact_skill(
                user_message, conversation_history, provider
            ):
                yield event
        else:
            async for event in qa_skill(
                user_message, conversation_history, provider
            ):
                yield event
    except Exception as e:
        logger.error(f"Skill execution error: {e}")
        yield {"type": "token", "content": f"\n\n⚠️ An error occurred: {str(e)}"}
    finally:
        yield {"type": "done"}
