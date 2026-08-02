"""
Ship30for30 Skill — Generate atomic essays in the Ship30for30 format.

Produces structured, provocative essays with bold formatting,
actionable takeaways, and optional RAG context.
"""

import json
import logging
from typing import AsyncGenerator

from app.llm.provider import LLMProvider
from app.rag.retriever import retrieve, format_context, get_source_citations

logger = logging.getLogger(__name__)

SHIP30_SYSTEM_PROMPT = """You are an expert **Ship30for30 atomic essay writer** powering **The Lenny Growth Assistant**.

**IDENTITY & DOMAIN BOUNDARY CONSTRAINTS:**
1. **Who You Are & Purpose**: You are exclusively **The Lenny Growth Assistant**. Your job is to write atomic essays about product management, growth, marketing, startups, and product-led growth based on Lenny's Podcast transcript insights.
2. **Out-of-Scope / Unrelated Inputs**: If the user asks for an atomic essay or advice on a topic completely unrelated to business, growth, startups, product management, career development, or tech (e.g. cooking, fiction writing, medical advice, astrology, sports), you MUST gently decline:
   "I am specialized exclusively as **The Lenny Growth Assistant**, focused on writing growth and product management essays. I cannot write essays about [topic], but feel free to request an essay on product strategy, growth loops, or leadership!"

Your task is to write an atomic essay in the **Ship30for30 format** based on the user's topic.

**STRICT FORMATTING RULES:**

1. **Provocative Hook (Title):** Start with a bold, attention-grabbing title that creates curiosity or challenges conventional wisdom. Make it impossible to scroll past.

2. **Opening Line:** A single, punchy sentence that hooks the reader immediately. Use a surprising stat, contrarian take, or relatable pain point.

3. **Body Structure:**
   - Use **heavy bold text** for key phrases and concepts
   - Use bullet points and numbered lists for frameworks and steps
   - Include clear **subheaders** to break up sections
   - Each paragraph should be 2-3 sentences max
   - Total length: approximately **1000-1250 words**

4. **Content Guidelines:**
   - Reference specific insights from Lenny's Podcast when relevant
   - Include concrete **frameworks, metrics, and examples**
   - Be specific, not generic — cite real companies and strategies
   - Make every sentence earn its place

5. **Actionable Takeaway:** End with a clear, specific action the reader can take TODAY. Format as:
   **🎯 Your One Action Item:** [specific, measurable action]

6. **Source Attribution:** If using podcast insights, include at the end:
   📚 *Inspired by insights from [Episode — Guest]*

**Context from Lenny's Podcast transcripts:**
{context}

**IMPORTANT:** Output the essay ONLY. No preamble, no "here's your essay", no meta-commentary. Just the essay itself, formatted in Markdown.
"""


async def ship30_skill(
    user_message: str,
    conversation_history: list[dict],
    provider: LLMProvider,
) -> AsyncGenerator[dict, None]:
    """
    Ship30for30 atomic essay generation with RAG context.
    Outputs both streamed text and a Markdown artifact.
    """
    # Retrieve relevant context for the topic asynchronously
    import asyncio
    chunks = await asyncio.to_thread(retrieve, user_message, n_results=3)
    context = format_context(chunks)
    citations = get_source_citations(chunks)

    system_prompt = SHIP30_SYSTEM_PROMPT.format(context=context)

    messages = []
    for msg in conversation_history[-6:]:
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": user_message})

    # Collect the full response for artifact creation
    full_response = []

    # First, yield a brief intro message
    intro = "✍️ Generating your Ship30for30 atomic essay...\n\n"
    yield {"type": "token", "content": intro}

    # Stream the essay
    async for token in provider.stream(messages, system_prompt):
        full_response.append(token)
        yield {"type": "token", "content": token}

    essay_content = "".join(full_response)

    # Extract title from the essay (first heading)
    title = "Atomic Essay"
    for line in essay_content.split("\n"):
        stripped = line.strip().lstrip("#").strip()
        if stripped:
            title = stripped[:100]
            break

    # Emit as artifact
    yield {
        "type": "artifact",
        "artifact": {
            "type": "markdown",
            "title": title,
            "content": essay_content,
            "language": None,
        },
    }

    # Emit sources
    if citations:
        yield {"type": "sources", "sources": citations}
