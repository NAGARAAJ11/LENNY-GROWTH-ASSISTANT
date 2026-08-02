/**
 * App — Enterprise Product Architecture Studio Root.
 *
 * 3-column layout: Sidebar | Enterprise Chat Engine | Artifact Studio Side Panel
 */

import { useState, useEffect, useCallback } from 'react';
import Sidebar from './components/Sidebar';
import ChatPanel from './components/ChatPanel';
import ArtifactViewer from './components/ArtifactViewer';
import { useSessions } from './hooks/useSessions';
import { useChat } from './hooks/useChat';
import './App.css';

export default function App() {
  const {
    sessions,
    activeSessionId,
    setActiveSessionId,
    createSession,
    deleteSession,
    renameSession,
    refreshSessions,
  } = useSessions();

  const {
    messages,
    isStreaming,
    artifacts,
    sources,
    sendMessage,
    cancelStream,
    loadMessages,
    clearMessages,
  } = useChat(activeSessionId);

  const [activeArtifact, setActiveArtifact] = useState(null);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [activeConfig, setActiveConfig] = useState({
    provider: 'ollama',
    model: 'llama3.2:3b',
    apiKeySet: false,
  });

  // Load messages when active session changes
  useEffect(() => {
    if (activeSessionId) {
      clearMessages();
      loadMessages(activeSessionId);
    }
  }, [activeSessionId, loadMessages, clearMessages]);

  // Auto-open side panel when a new artifact is created
  useEffect(() => {
    if (artifacts.length > 0) {
      setActiveArtifact(artifacts[artifacts.length - 1]);
    }
  }, [artifacts]);

  // Refresh sidebar after streaming completes
  useEffect(() => {
    if (!isStreaming && messages.length > 0) {
      refreshSessions();
    }
  }, [isStreaming, messages.length, refreshSessions]);

  const handleNewChat = useCallback(async () => {
    clearMessages();
    setActiveArtifact(null);
    await createSession();
  }, [clearMessages, createSession]);

  const handleSelectSession = useCallback(
    (id) => {
      if (id !== activeSessionId) {
        setActiveArtifact(null);
        setActiveSessionId(id);
      }
    },
    [activeSessionId, setActiveSessionId]
  );

  const handleViewArtifact = useCallback((artifact) => {
    setActiveArtifact(artifact);
  }, []);

  const handleCloseArtifact = useCallback(() => {
    setActiveArtifact(null);
  }, []);

  const handleConfigChange = useCallback((newConfig) => {
    setActiveConfig((prev) => ({
      ...prev,
      ...newConfig,
    }));
  }, []);

  return (
    <div
      className={`app-layout ${activeArtifact ? 'artifact-open' : ''} ${
        sidebarCollapsed ? 'sidebar-collapsed' : ''
      }`}
    >
      {/* Mobile Sidebar Toggle Button */}
      <button
        className="sidebar-toggle-mobile"
        onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
        id="sidebar-toggle"
      >
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <line x1="3" y1="6" x2="21" y2="6" />
          <line x1="3" y1="12" x2="21" y2="12" />
          <line x1="3" y1="18" x2="21" y2="18" />
        </svg>
      </button>

      {/* Enterprise Sidebar */}
      <Sidebar
        sessions={sessions}
        activeSessionId={activeSessionId}
        onSelectSession={handleSelectSession}
        onNewChat={handleNewChat}
        onDeleteSession={deleteSession}
        onRenameSession={renameSession}
        onConfigChange={handleConfigChange}
        artifacts={artifacts}
        onViewArtifact={handleViewArtifact}
      />

      {/* Main Chat Panel */}
      <ChatPanel
        messages={messages}
        isStreaming={isStreaming}
        sources={sources}
        activeConfig={activeConfig}
        onSendMessage={sendMessage}
        onCancelStream={cancelStream}
        onViewArtifact={handleViewArtifact}
        onConfigChange={handleConfigChange}
        onToggleSidebar={() => setSidebarCollapsed(!sidebarCollapsed)}
      />

      {/* Artifact Studio Panel */}
      {activeArtifact && (
        <ArtifactViewer
          artifact={activeArtifact}
          onClose={handleCloseArtifact}
        />
      )}
    </div>
  );
}
