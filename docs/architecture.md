# Lenny Growth Assistant — Architecture Document

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│              Frontend (Vite + React + Dark UI)                  │
│  ┌──────────┐  ┌──────────────┐  ┌──────────────────────────┐  │
│  │ Chat UI  │  │ Session Mgmt │  │ Artifact Viewer (iframe)  │  │
│  │ (stream) │  │ (sidebar)    │  │ Markdown + HTML renderer  │  │
│  └──────────┘  └──────────────┘  └──────────────────────────┘  │
└─────────────────────────┬───────────────────────────────────────┘
                          │ REST + SSE streaming
┌─────────────────────────▼───────────────────────────────────────┐
│                     FastAPI Backend                              │
│  ┌────────────┐  ┌─────────────┐  ┌──────────────────────────┐  │
│  │ Chat API   │  │ Agent Router │  │ Multi-LLM Config Layer   │  │
│  │ /sessions  │  │ (skill      │  │ (Ollama, OpenAI, Claude, │  │
│  │ /messages  │  │  selection)  │  │  Gemini runtime toggle)  │  │
│  └────────────┘  └─────────────┘  └──────────────────────────┘  │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │                    Skills / Tools                           │  │
│  │  ┌─────────────┐  ┌──────────────┐  ┌──────────────────┐  │  │
│  │  │ Q&A Agent   │  │ Ship30for30  │  │ Artifact Gen     │  │  │
│  │  │ (RAG)       │  │ Essay Writer │  │ (HTML/MD/Code)   │  │  │
│  │  └─────────────┘  └──────────────┘  └──────────────────┘  │  │
│  └────────────────────────────────────────────────────────────┘  │
│  ┌────────────────┐  ┌──────────────────────────────────────┐   │
│  │ ChromaDB       │  │ SQLite / PostgreSQL                  │   │
│  │ (Vector Store) │  │ (Sessions, Messages, Artifacts,      │   │
│  │                │  │  Documents, Settings)                │   │
│  └────────────────┘  └──────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

## Database Schema (ERD)

```
┌──────────────────┐        ┌──────────────────┐        ┌──────────────────┐
│     sessions     │        │     messages     │        │    artifacts     │
├──────────────────┤        ├──────────────────┤        ├──────────────────┤
│ id (PK, UUID)    │───┐    │ id (PK, UUID)    │───┐    │ id (PK, UUID)    │
│ title (VARCHAR)  │   │    │ session_id (FK)  │   │    │ message_id (FK)  │
│ created_at (TS)  │   └───>│ role (VARCHAR)   │   └───>│ type (VARCHAR)   │
│ updated_at (TS)  │        │ content (TEXT)   │        │ title (VARCHAR)  │
└──────────────────┘        │ metadata (JSON)  │        │ content (TEXT)   │
                            │ created_at (TS)  │        │ language (VARCHAR)│
                            └──────────────────┘        │ created_at (TS)  │
                                                        └──────────────────┘

┌──────────────────┐        ┌──────────────────┐
│    documents     │        │     settings     │
├──────────────────┤        ├──────────────────┤
│ id (PK, UUID)    │        │ key (PK, VARCHAR)│
│ title (VARCHAR)  │        │ value (TEXT)     │
│ guest (VARCHAR)  │        │ updated_at (TS)  │
│ source_file (UNI)│        └──────────────────┘
│ chunk_count (INT)│
│ created_at (TS)  │
└──────────────────┘
```

## API Endpoints

### Sessions & Chat

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/sessions` | Create new chat session |
| `GET` | `/api/sessions` | List all sessions |
| `GET` | `/api/sessions/{id}` | Get session with messages & artifacts |
| `PATCH` | `/api/sessions/{id}` | Rename session |
| `DELETE` | `/api/sessions/{id}` | Delete session (cascade) |
| `POST` | `/api/sessions/{id}/messages` | Send message, stream response (SSE) |

### Artifacts

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/artifacts` | Create a standalone artifact |
| `GET` | `/api/artifacts/{id}` | Get artifact by ID |

### Documents

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/documents` | List ingested transcript documents |
| `GET` | `/api/documents/stats` | ChromaDB vector store statistics |
| `POST` | `/api/documents/upload` | Upload document (placeholder endpoint) |

### History

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/history` | Global paginated message history |

### Config & Health

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/config` | Get active LLM configuration |
| `PUT` | `/api/config` | Update provider, model, or API key |
| `GET` | `/api/config/models` | List installed local Ollama models |
| `GET` | `/api/health` | Service health status |

---

## LLM Provider Abstraction

All providers implement the abstract base `LLMProvider.stream(messages, system_prompt)` async generator:

- **OllamaProvider**: Local inference via `POST /api/chat`
- **OpenAIProvider**: Cloud inference via `openai` AsyncOpenAI SDK
- **AnthropicProvider**: Cloud inference via `anthropic` AsyncAnthropic SDK
- **GeminiProvider**: Cloud inference via `google-genai` SDK


## RAG Pipeline

1. **Ingestion**: Clone → Parse MD/frontmatter → Chunk (1000 char, 200 overlap) → ChromaDB
2. **Retrieval**: Query → ChromaDB cosine search → Top-8 chunks → Format context
3. **Generation**: System prompt + context + history → LLM stream → Response with citations
