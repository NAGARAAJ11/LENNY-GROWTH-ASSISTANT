/**
 * useChat Hook — Manages chat messaging with SSE streaming.
 *
 * Handles sending messages, streaming responses, extracting artifacts,
 * and managing the message array state.
 */

import { useState, useCallback, useRef } from 'react';

const API_BASE = 'http://localhost:8000/api';

export function useChat(sessionId) {
  const [messages, setMessages] = useState([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [artifacts, setArtifacts] = useState([]);
  const [sources, setSources] = useState([]);
  const abortRef = useRef(null);

  /**
   * Load messages for a session from the API.
   */
  const loadMessages = useCallback(async (sid) => {
    const id = sid || sessionId;
    if (!id) return;

    try {
      const resp = await fetch(`${API_BASE}/sessions/${id}`);
      if (!resp.ok) return;
      const data = await resp.json();

      setMessages(
        (data.messages || []).map((m) => ({
          id: m.id,
          role: m.role,
          content: m.content,
          artifacts: m.artifacts || [],
          created_at: m.created_at,
        }))
      );

      // Collect all artifacts from loaded messages
      const allArtifacts = [];
      for (const m of data.messages || []) {
        for (const a of m.artifacts || []) {
          allArtifacts.push(a);
        }
      }
      setArtifacts(allArtifacts);
    } catch (err) {
      console.error('Failed to load messages:', err);
    }
  }, [sessionId]);

  /**
   * Send a message and stream the assistant's response via SSE.
   */
  const sendMessage = useCallback(
    async (content) => {
      if (!content.trim() || isStreaming) return;

      let targetSessionId = sessionId;
      if (!targetSessionId) {
        try {
          const createResp = await fetch(`${API_BASE}/sessions`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title: content.trim().slice(0, 50) }),
          });
          if (createResp.ok) {
            const newSession = await createResp.json();
            targetSessionId = newSession.id;
          } else {
            return;
          }
        } catch (err) {
          console.error('Failed to auto-create session:', err);
          return;
        }
      }

      // Add user message optimistically
      const userMsg = {
        id: `user-${Date.now()}`,
        role: 'user',
        content: content.trim(),
        artifacts: [],
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, userMsg]);
      setSources([]);

      // Add placeholder assistant message
      const assistantId = `assistant-${Date.now()}`;
      const assistantMsg = {
        id: assistantId,
        role: 'assistant',
        content: '',
        artifacts: [],
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, assistantMsg]);
      setIsStreaming(true);

      try {
        const controller = new AbortController();
        abortRef.current = controller;

        const resp = await fetch(
          `${API_BASE}/sessions/${targetSessionId}/messages`,
          {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ content: content.trim() }),
            signal: controller.signal,
          }
        );

        if (!resp.ok) {
          throw new Error(`HTTP ${resp.status}: ${resp.statusText}`);
        }

        const reader = resp.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });

          // Process complete SSE lines
          const lines = buffer.split('\n');
          buffer = lines.pop() || '';

          for (const line of lines) {
            if (!line.startsWith('data: ')) continue;
            const jsonStr = line.slice(6).trim();
            if (!jsonStr) continue;

            try {
              const event = JSON.parse(jsonStr);

              if (event.type === 'token') {
                setMessages((prev) =>
                  prev.map((m) =>
                    m.id === assistantId
                      ? { ...m, content: m.content + event.content }
                      : m
                  )
                );
              } else if (event.type === 'artifact') {
                const artifact = event.artifact;
                setArtifacts((prev) => [...prev, artifact]);
                setMessages((prev) =>
                  prev.map((m) =>
                    m.id === assistantId
                      ? { ...m, artifacts: [...m.artifacts, artifact] }
                      : m
                  )
                );
              } else if (event.type === 'sources') {
                setSources(event.sources || []);
              } else if (event.type === 'error') {
                setMessages((prev) =>
                  prev.map((m) =>
                    m.id === assistantId
                      ? {
                          ...m,
                          content:
                            m.content +
                            `\n\n⚠️ Error: ${event.content}`,
                        }
                      : m
                  )
                );
              } else if (event.type === 'done') {
                // Stream complete
              }
            } catch (parseErr) {
              // Ignore malformed JSON
            }
          }
        }
      } catch (err) {
        if (err.name !== 'AbortError') {
          console.error('Stream error:', err);
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantId
                ? {
                    ...m,
                    content:
                      m.content ||
                      `⚠️ Failed to get response. Make sure the backend is running and your LLM provider is configured.\n\nError: ${err.message}`,
                  }
                : m
            )
          );
        }
      } finally {
        setIsStreaming(false);
        abortRef.current = null;
      }
    },
    [sessionId, isStreaming]
  );

  /**
   * Cancel an in-progress stream.
   */
  const cancelStream = useCallback(() => {
    if (abortRef.current) {
      abortRef.current.abort();
      setIsStreaming(false);
    }
  }, []);

  /**
   * Clear all messages and artifacts (for session switch).
   */
  const clearMessages = useCallback(() => {
    setMessages([]);
    setArtifacts([]);
    setSources([]);
  }, []);

  return {
    messages,
    isStreaming,
    artifacts,
    sources,
    sendMessage,
    cancelStream,
    loadMessages,
    clearMessages,
  };
}
