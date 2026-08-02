.PHONY: setup ingest backend frontend dev clean

# ====================================
# Lenny Growth Assistant — Commands
# ====================================

setup:
	@echo "📦 Installing backend dependencies..."
	cd backend && pip install -r requirements.txt
	@echo "📦 Installing frontend dependencies..."
	cd frontend && npm install
	@echo "✅ Setup complete!"

ingest:
	@echo "📚 Ingesting Lenny's Podcast transcripts..."
	cd backend && python -m scripts.ingest_transcripts

backend:
	@echo "🚀 Starting FastAPI backend on :8000..."
	cd backend && uvicorn app.main:app --reload --port 8000

frontend:
	@echo "🎨 Starting Vite frontend on :5173..."
	cd frontend && npm run dev

dev:
	@echo "🔥 Starting both backend and frontend..."
	$(MAKE) backend & $(MAKE) frontend

clean:
	@echo "🧹 Cleaning generated data..."
	rm -rf backend/chroma_data backend/lenny.db backend/transcripts
	@echo "✅ Cleaned!"
