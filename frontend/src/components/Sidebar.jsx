/**
 * Sidebar Component — Bold Typography, Crisp Spacing & SVG Icons.
 */

import { useState } from 'react';
import LLMToggle from './LLMToggle';

export default function Sidebar({
  sessions,
  currentSessionId,
  onSelectSession,
  onNewChat,
  onDeleteSession,
  onRenameSession,
  config,
  onConfigChange,
}) {
  const [editingId, setEditingId] = useState(null);
  const [editTitle, setEditTitle] = useState('');

  const handleStartRename = (session, e) => {
    e.stopPropagation();
    setEditingId(session.id);
    setEditTitle(session.title || '');
  };

  const handleSaveRename = (session, e) => {
    e.stopPropagation();
    if (editTitle.trim() && editTitle !== session.title) {
      onRenameSession(session.id, editTitle.trim());
    }
    setEditingId(null);
  };

  const handleKeyDown = (session, e) => {
    if (e.key === 'Enter') handleSaveRename(session, e);
    if (e.key === 'Escape') setEditingId(null);
  };

  const groupSessions = () => {
    const today = [];
    const yesterday = [];
    const previous7Days = [];
    const older = [];

    const now = new Date();
    const todayStart = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
    const yesterdayStart = todayStart - 86400000;
    const sevenDaysAgo = todayStart - 6 * 86400000;

    sessions.forEach((s) => {
      const time = new Date(s.updated_at || s.created_at).getTime();
      if (time >= todayStart) today.push(s);
      else if (time >= yesterdayStart) yesterday.push(s);
      else if (time >= sevenDaysAgo) previous7Days.push(s);
      else older.push(s);
    });

    return [
      { label: 'TODAY', items: today },
      { label: 'YESTERDAY', items: yesterday },
      { label: 'PREVIOUS 7 DAYS', items: previous7Days },
      { label: 'OLDER', items: older },
    ].filter((g) => g.items.length > 0);
  };

  const groups = groupSessions();

  return (
    <aside className="sidebar">
      {/* Top Header Logo */}
      <div className="sidebar-header">
        <div className="sidebar-logo">
          <div className="logo-icon-badge">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
              <circle cx="12" cy="12" r="10" />
              <path d="M12 8v8M8 12h8" />
            </svg>
          </div>
          <span className="sidebar-logo-text">Lenny Assistant</span>
        </div>
      </div>

      {/* Prominent + Start New Chat Button */}
      <div className="sidebar-action-container">
        <button className="new-chat-btn" onClick={onNewChat}>
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
            <line x1="12" y1="5" x2="12" y2="19" />
            <line x1="5" y1="12" x2="19" y2="12" />
          </svg>
          <span>Start new chat</span>
        </button>
      </div>

      {/* Grouped Session History List */}
      <div className="session-list">
        {groups.length === 0 ? (
          <div className="session-empty">
            <span>No previous chats</span>
          </div>
        ) : (
          groups.map((group) => (
            <div key={group.label} className="session-group">
              <span className="group-label">{group.label}</span>
              {group.items.map((session) => {
                const isActive = session.id === currentSessionId;
                const isEditing = session.id === editingId;

                return (
                  <div
                    key={session.id}
                    className={`session-item ${isActive ? 'active' : ''}`}
                    onClick={() => onSelectSession(session.id)}
                  >
                    <svg className="session-icon" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
                    </svg>

                    {isEditing ? (
                      <input
                        type="text"
                        className="session-rename-input"
                        value={editTitle}
                        onChange={(e) => setEditTitle(e.target.value)}
                        onBlur={(e) => handleSaveRename(session, e)}
                        onKeyDown={(e) => handleKeyDown(session, e)}
                        autoFocus
                        onClick={(e) => e.stopPropagation()}
                      />
                    ) : (
                      <span className="session-title">{session.title || 'Untitled Chat'}</span>
                    )}

                    {!isEditing && (
                      <div className="session-actions">
                        <button
                          className="session-action-btn"
                          title="Rename"
                          onClick={(e) => handleStartRename(session, e)}
                        >
                          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                            <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
                            <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
                          </svg>
                        </button>
                        <button
                          className="session-action-btn delete"
                          title="Delete"
                          onClick={(e) => {
                            e.stopPropagation();
                            onDeleteSession(session.id);
                          }}
                        >
                          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                            <polyline points="3 6 5 6 21 6" />
                            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                          </svg>
                        </button>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          ))
        )}
      </div>

      {/* Bottom Intelligence Engine Switcher */}
      <div className="sidebar-footer">
        <LLMToggle currentConfig={config} onConfigChange={onConfigChange} />
      </div>
    </aside>
  );
}
