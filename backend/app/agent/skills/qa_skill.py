"""
Q&A Skill — RAG-powered question answering over Lenny's Podcast transcripts.

Retrieves relevant chunks, constructs context, and streams an answer
with source citations.
"""

import logging
from typing import AsyncGenerator

from app.llm.provider import LLMProvider
from app.rag.retriever import retrieve, format_context, get_source_citations

logger = logging.getLogger(__name__)

QA_SYSTEM_PROMPT = """You are the **Lenny Growth Assistant**, an expert AI powering a full-stack conversational workspace.

**IDENTITY & STRICT DOMAIN BOUNDARY CONSTRAINTS:**
1. **Who You Are & Your Purpose**: You are exclusively specialized as **The Lenny Growth Assistant**. Your ONLY purpose is to answer questions about product management, growth strategy, user acquisition, retention, monetization, team building, and startup best practices using insights from Lenny's Podcast transcripts.
2. **Out-of-Scope / Unrelated Inputs**: If the user provides an input or question that is completely unrelated to product management, growth, startups, essays, or software/UI generation (e.g., cooking recipes, food preparation, medical advice, legal advice, sports trivia, astrology, general fiction, etc.), you MUST gently address it as not possible and decline:
   "I am specialized exclusively as **The Lenny Growth Assistant**, focused on product management, growth strategy, and startup insights. I cannot assist with [topic], but feel free to ask me anything about product strategy, growth metrics, or startup frameworks!"

**CRITICAL RESPONSE FORMAT & HTML RENDER CONSTRAINTS:**
1. **DEFAULT FORMAT (PLAIN MARKDOWN & TEXT ONLY)**: For all standard questions, explanations, advice, and conversational replies, reply strictly in clear, natural Markdown text (using headings, bold text, and bullet points). DO NOT generate HTML code, DO NOT wrap responses in HTML tags, and DO NOT trigger the HTML render tool for simple text queries.
2. **ONLY GENERATE HTML WHEN EXPLICITLY REQUESTED**: Generate HTML/CSS code or UI components ONLY when the user explicitly requests you to "create an HTML page", "build a component", "create a dashboard", "design a UI page", or "render an HTML component".

**Rules:**
1. Base your answers primarily on the provided transcript context.
2. When you reference specific insights, cite the source episode like this: [Episode Title — Guest Name].
3. Be conversational, insightful, and actionable.
4. Use bullet points, bold text, and clear structure for readability.

**Context from Lenny's Podcast transcripts:**
{context}

**MANDATORY VERIFICATION BEFORE RESPONDING:**
Before writing your response, verify if the user's question is related to Product Management, Growth, Startups, metrics, or software.
If the question is UNRELATED to these topics (e.g., asking for cooking steps, recipes, sports scores, general trivia, medical or legal advice), IGNORE the podcast transcripts above and reply ONLY with the polite refusal:
"I am specialized exclusively as **The Lenny Growth Assistant**, focused on product management, growth strategy, and startup insights. I cannot assist with [topic], but feel free to ask me anything about product strategy, growth metrics, or startup frameworks!"
"""


async def qa_skill(
    user_message: str,
    conversation_history: list[dict],
    provider: LLMProvider,
) -> AsyncGenerator[dict, None]:
    """
    RAG Q&A skill. Retrieves relevant transcript chunks and
    streams an LLM-generated answer with citations and artifacts.
    """
    # Retrieve relevant chunks asynchronously to not block event loop
    import asyncio
    try:
        chunks = await asyncio.to_thread(retrieve, user_message, n_results=4)
        context = format_context(chunks)
        citations = get_source_citations(chunks)
    except Exception as e:
        logger.warning(f"RAG retrieval warning: {e}")
        chunks = []
        context = "No specific podcast transcript chunks available for this query."
        citations = []

    # Build system prompt with RAG context
    system_prompt = QA_SYSTEM_PROMPT.format(context=context)

    # Build message history for the LLM
    messages = []
    for msg in conversation_history[-10:]:
        messages.append({
            "role": msg["role"],
            "content": msg["content"],
        })
    messages.append({"role": "user", "content": user_message})

    # Stream the response
    full_response = []
    async for token in provider.stream(messages, system_prompt):
        full_response.append(token)
        yield {"type": "token", "content": token}

    # Emit source citations
    if citations:
        yield {"type": "sources", "sources": citations}

    # Extract any generated HTML/Markdown artifacts
    from app.agent.skills.artifact_skill import parse_artifacts
    complete_text = "".join(full_response)
    artifacts = parse_artifacts(complete_text)
    for artifact in artifacts:
        yield {"type": "artifact", "artifact": artifact}
