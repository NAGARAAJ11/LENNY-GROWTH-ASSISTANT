# Lenny Growth Assistant — Product Requirements Document (PRD)

## 1. Problem Statement

Product managers, growth leaders, and startup founders consume hours of podcast content but struggle to recall, reference, and apply specific insights when they need them most. Lenny's Podcast is a treasure trove of product wisdom — but it's locked in 200+ hours of audio.

## 2. Solution & Architectural Philosophy

An AI-powered conversational workspace inspired by ChatGPT & Claude UI that:
1. **Ingests** all Lenny's Podcast transcripts into a searchable vector store.
2. **Answers questions** with RAG-powered responses citing specific episodes.
3. **Generates** Ship30for30-style atomic essays on product/growth topics.
4. **Creates & renders** rich artifacts (HTML, Markdown, code) in an interactive split side panel.

---

## 3. User Stories

| ID | Story | Priority |
|----|-------|----------|
| U1 | As a PM, I want to ask questions about growth strategies and get answers backed by podcast insights | P0 |
| U2 | As a content creator, I want to generate atomic essays based on podcast wisdom | P0 |
| U3 | As a user, I want to switch between Ollama (Local), OpenAI, Claude, and Gemini | P0 |
| U4 | As a user, I want my chat history persisted across sessions | P0 |
| U5 | As a user, I want to view generated artifacts (HTML, markdown, code) in a side panel | P0 |
| U6 | As a user, I want to see which podcast episodes my answers come from | P1 |
| U7 | As a user, I want a premium, dark-themed ChatGPT & Claude inspired interface | P1 |

---

## 4. Feature Specifications

### 4.1 Database Layer (Postgres / SQLite)
- Persistence of chat sessions, messages, artifacts, documents, and settings.
- Target database: **PostgreSQL** (Supabase or Railway) for production, with **SQLite** fallback for local testing.

### 4.2 Multi-Model Provider Layer
- Dynamic runtime switcher supporting 4 providers:
  - **Ollama** (Local): `llama3.2:3b` and local models
  - **OpenAI**: `gpt-4o-mini`, `gpt-4o`, `o3-mini`
  - **Anthropic**: `claude-sonnet-4-20250514`, `claude-3-5-haiku`
  - **Google Gemini**: `gemini-2.5-flash-lite`, `gemini-flash-latest`

### 4.3 RAG Knowledge Base
- Ingestion of transcripts from the public `ChatPRD/lennys-podcast-transcripts` repository.
- Sentence embeddings stored in ChromaDB vector store.

### 4.4 Content Generation (Ship30for30 Style)
- Enforces Ship30for30 atomic essay structure: ~1250 words, provocative hook title, bold formatting, subheaders, and actionable takeaway (`🎯 Your One Action Item`).

### 4.5 Claude-Style Artifact Viewer UI
- Immersive split-pane layout showing Chat on left and Artifact panel on right.
- Supports Live HTML/CSS interactive iframe preview, Markdown rendering, and code syntax highlighting with copy features.


---

## 5. Success Metrics

- ✅ End-to-end demo: Ask a question → get RAG-backed answer with citations.
- ✅ Ship30 essay generation with proper formatting.
- ✅ Artifact rendering (HTML in iframe, Markdown styled).
- ✅ Session persistence and management.
- ✅ LLM provider toggle working.
- ✅ Sub-2-second time-to-first-token on local Ollama.

---

## 6. Scope

### MVP (This Build)
- Chat UI with streaming SSE.
- RAG over podcast transcripts.
- Ship30for30 essay generation.
- Artifact viewer (HTML/Markdown/Code).
- Session CRUD.
- LLM toggle (Ollama/Claude/OpenAI).
- Database support for SQLite and PostgreSQL.

### Stretch (Future)
- Voice input/output.
- Multi-user auth.
- Export artifacts as PDF.
- Scheduled essay generation.
- Podcast episode player integration.
- Fine-tuned models on podcast content.
