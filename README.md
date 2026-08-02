# 🧠 Lenny Growth Assistant

An AI-powered conversational assistant that ingests **Lenny's Podcast** transcripts, enables intelligent Q&A with RAG, generates **Ship30for30-style** atomic essays, and renders rich artifacts in a ChatGPT-like workspace.

---

## ✨ Features

- **💬 ChatGPT & Claude-Style Interface** — Multi-model toggle, streaming responses, session management, dark mode
- **🔍 RAG-powered Q&A** — Semantic search over 269+ Lenny's Podcast transcripts with source citations
- **✍️ Ship30for30 Essays** — Generate atomic essays with provocative hooks and actionable takeaways (~1250 words)
- **📄 Claude Artifact Viewer** — Render Markdown, HTML/CSS live UI, and code artifacts in a split side panel
- **🔄 Multi-Model LLM Toggle** — Switch between Ollama (Local), OpenAI, Anthropic Claude, and Google Gemini at runtime
- **🗄️ Persistent Sessions** — SQLite (default) or PostgreSQL database for persistent chat history

---

## 🏗️ Architecture

```
Frontend (Vite + React)  ←→  FastAPI Backend  ←→  ChromaDB + SQLite / Postgres
                                     ↕
                    Ollama / OpenAI / Anthropic / Gemini
```

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- **Ollama** ([install](https://ollama.ai)) with a model pulled:
  ```bash
  ollama pull llama3.2:3b
  ```

### 1. Clone & Setup

```bash
# Copy environment config
cp .env.example .env

# Install backend dependencies
cd backend
pip install -r requirements.txt

# Install frontend dependencies
cd ../frontend
npm install
```

### 2. Ingest Transcripts

```bash
cd backend
python -m scripts.ingest_transcripts
```

> ⏱️ Ingests transcripts from `ChatPRD/lennys-podcast-transcripts` into ChromaDB.

### 3. Start the App

**Terminal 1 — Backend:**
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```bash
cd frontend
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## ⚙️ Configuration & Switching LLMs

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | `ollama` | `ollama` \| `openai` \| `anthropic` \| `gemini` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `llama3.2:3b` | Default Ollama model |
| `OPENAI_API_KEY` | — | OpenAI API key |
| `OPENAI_MODEL` | `gpt-4o-mini` | Default OpenAI model |
| `ANTHROPIC_API_KEY` | — | Anthropic API key |
| `ANTHROPIC_MODEL` | `claude-sonnet-4-20250514` | Default Anthropic model |
| `GEMINI_API_KEY` | — | Google Gemini API key |
| `DATABASE_URL` | `sqlite+aiosqlite:///./lenny.db` | Database connection string |

### How to Switch Providers
You can switch providers dynamically in the application interface:
1. Click the engine selector in the top bar or sidebar footer.
2. Choose **Ollama**, **OpenAI**, **Claude**, or **Gemini**.
3. Select your model or paste your API Key directly in the UI dropdown.

### Using PostgreSQL

```bash
# Start PostgreSQL via Docker
docker-compose up -d

# Update .env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/lenny
```

---

## 🧪 Testing

```bash
cd backend
python -m pytest tests/ -v
```

---

## 📁 Project Structure

```
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI application
│   │   ├── config.py         # Environment configuration
│   │   ├── database.py       # SQLAlchemy models & engine
│   │   ├── routers/          # API endpoints
│   │   ├── llm/              # LLM provider abstraction
│   │   ├── rag/              # ChromaDB ingestion & retrieval
│   │   └── agent/            # Skill router & tools
│   ├── scripts/
│   │   └── ingest_transcripts.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # React components
│   │   ├── hooks/            # Custom React hooks
│   │   └── styles/           # CSS design system
│   └── package.json
├── docs/                     # Architecture & design docs
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 📜 License

Built for the BayOne AI placement challenge.
