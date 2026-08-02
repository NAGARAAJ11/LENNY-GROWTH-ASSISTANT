"""
API tests for the Lenny Growth Assistant backend.
Uses standard TestClient to ensure lifespan events (like DB initialization) run.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="module")
def client():
    # Context manager triggers lifespan events (init_db, etc.)
    with TestClient(app) as c:
        yield c


def test_health_check(client):
    """Health endpoint should return 200."""
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"


def test_create_session(client):
    """Should create a new chat session."""
    resp = client.post("/api/sessions", json={"title": "Test Session"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "Test Session"
    assert "id" in data


def test_list_sessions(client):
    """Should list sessions."""
    # Create a session first
    client.post("/api/sessions", json={"title": "Session 1"})
    resp = client.get("/api/sessions")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)


def test_get_session(client):
    """Should get a session with messages."""
    create_resp = client.post("/api/sessions", json={"title": "Detail Test"})
    session_id = create_resp.json()["id"]

    resp = client.get(f"/api/sessions/{session_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == session_id
    assert "messages" in data


def test_delete_session(client):
    """Should delete a session."""
    create_resp = client.post("/api/sessions", json={"title": "To Delete"})
    session_id = create_resp.json()["id"]

    resp = client.delete(f"/api/sessions/{session_id}")
    assert resp.status_code == 204

    # Verify it's gone
    resp = client.get(f"/api/sessions/{session_id}")
    assert resp.status_code == 404


def test_rename_session(client):
    """Should rename a session."""
    create_resp = client.post("/api/sessions", json={"title": "Old Name"})
    session_id = create_resp.json()["id"]

    resp = client.patch(
        f"/api/sessions/{session_id}",
        json={"title": "New Name"},
    )
    assert resp.status_code == 200
    assert resp.json()["title"] == "New Name"


def test_get_config(client):
    """Should return current LLM config."""
    resp = client.get("/api/config")
    assert resp.status_code == 200
    data = resp.json()
    assert "provider" in data
    assert "model" in data


def test_update_config(client):
    """Should update LLM provider."""
    resp = client.put(
        "/api/config",
        json={"provider": "ollama", "model": "llama3.1:8b"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["provider"] == "ollama"
