/**
 * useSessions Hook — Manages chat session CRUD operations.
 */

import { useState, useCallback, useEffect } from 'react';

const API_BASE = 'http://localhost:8000/api';

export function useSessions() {
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  /**
   * Load all sessions from the API.
   */
  const loadSessions = useCallback(async () => {
    try {
      const resp = await fetch(`${API_BASE}/sessions`);
      if (!resp.ok) throw new Error('Failed to load sessions');
      const data = await resp.json();
      setSessions(data);
      return data;
    } catch (err) {
      console.error('Failed to load sessions:', err);
      return [];
    } finally {
      setIsLoading(false);
    }
  }, []);

  /**
   * Create a new session and set it as active.
   */
  const createSession = useCallback(async (title = 'New Chat') => {
    try {
      const resp = await fetch(`${API_BASE}/sessions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title }),
      });
      if (!resp.ok) throw new Error('Failed to create session');
      const session = await resp.json();
      setSessions((prev) => [session, ...prev]);
      setActiveSessionId(session.id);
      return session;
    } catch (err) {
      console.error('Failed to create session:', err);
      return null;
    }
  }, []);

  /**
   * Delete a session.
   */
  const deleteSession = useCallback(
    async (id) => {
      try {
        const resp = await fetch(`${API_BASE}/sessions/${id}`, {
          method: 'DELETE',
        });
        if (!resp.ok) throw new Error('Failed to delete session');
        setSessions((prev) => prev.filter((s) => s.id !== id));
        if (activeSessionId === id) {
          setActiveSessionId(null);
        }
      } catch (err) {
        console.error('Failed to delete session:', err);
      }
    },
    [activeSessionId]
  );

  /**
   * Rename a session.
   */
  const renameSession = useCallback(async (id, title) => {
    try {
      const resp = await fetch(`${API_BASE}/sessions/${id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title }),
      });
      if (!resp.ok) throw new Error('Failed to rename session');
      const updated = await resp.json();
      setSessions((prev) =>
        prev.map((s) => (s.id === id ? { ...s, title: updated.title } : s))
      );
    } catch (err) {
      console.error('Failed to rename session:', err);
    }
  }, []);

  /**
   * Refresh the session list (e.g., after a message updates the title).
   */
  const refreshSessions = useCallback(async () => {
    await loadSessions();
  }, [loadSessions]);

  // Initial load + auto-create first session
  useEffect(() => {
    const init = async () => {
      const data = await loadSessions();
      if (data.length === 0) {
        await createSession();
      } else if (!activeSessionId) {
        setActiveSessionId(data[0].id);
      }
    };
    init();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return {
    sessions,
    activeSessionId,
    isLoading,
    setActiveSessionId,
    createSession,
    deleteSession,
    renameSession,
    loadSessions,
    refreshSessions,
  };
}
