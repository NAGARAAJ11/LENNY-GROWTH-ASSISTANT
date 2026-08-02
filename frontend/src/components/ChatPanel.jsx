/**
 * ChatPanel Component — Bold Headings, "Thinking..." Indicator & Refined Text Generation.
 */

import { useState, useRef, useEffect } from 'react';
import MessageBubble from './MessageBubble';

const SUGGESTIONS = [
  {
    icon: (
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" />
      </svg>
    ),
    label: 'B2B SaaS Growth Loops',
    prompt: 'What are the most effective B2B SaaS growth loops according to Lenny\'s podcast guests?',
  },
  {
    icon: (
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <line x1="18" y1="20" x2="18" y2="10" />
        <line x1="12" y1="20" x2="12" y2="4" />
        <line x1="6" y1="20" x2="6" y2="14" />
      </svg>
    ),
    label: '90-Day User Retention',
    prompt: 'How do top product leaders measure and improve 90-day user retention rates?',
  },
  {
    icon: (
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />
      </svg>
    ),
    label: 'PLG to Enterprise Pricing',
    prompt: 'What pricing strategies work best when transitioning from PLG to Enterprise sales?',
  },
  {
    icon: (
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M12 20h9" />
        <path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z" />
      </svg>
    ),
    label: 'Ship30 Atomic Essay',
    prompt: 'Write a Ship30 atomic essay on building a high-velocity product team culture.',
  },
];

export default function ChatPanel({
  messages,
  isStreaming,
  onSendMessage,
  onStopStreaming,
  onViewArtifact,
  activeSessionTitle,
  config,
  onToggleSidebar,
}) {
  const [input, setInput] = useState('');
  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  useEffect(() => {
    const ta = textareaRef.current;
    if (ta) {
      ta.style.height = 'auto';
      ta.style.height = Math.min(ta.scrollHeight, 200) + 'px';
    }
  }, [input]);

  const handleSend = (explicitText) => {
    const content = typeof explicitText === 'string' ? explicitText : input;
    if (typeof content === 'string' && content.trim() && !isStreaming) {
      onSendMessage(content.trim());
      setInput('');
      if (textareaRef.current) {
        textareaRef.current.style.height = 'auto';
      }
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const isWelcomeScreen = messages.length === 0;

  // Check if last message is empty or user is waiting for first assistant token
  const lastMessage = messages[messages.length - 1];
  const isWaitingForToken =
    isStreaming &&
    (!lastMessage || lastMessage.role === 'user' || !lastMessage.content);

  return (
    <div className="chat-panel">
      {/* Top Header */}
      <div className="chat-top-bar">
        <div className="chat-top-bar-left">
          <button
            className="sidebar-toggle-btn"
            onClick={onToggleSidebar}
            title="Toggle sidebar"
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <rect x="3" y="3" width="18" height="18" rx="2" ry="2" />
              <line x1="9" y1="3" x2="9" y2="21" />
            </svg>
          </button>
          <h2 className="top-bar-title">{activeSessionTitle || 'Lenny Growth Assistant'}</h2>
        </div>
      </div>

      {/* Main Messages View */}
      {isWelcomeScreen ? (
        <div className="welcome-screen">
          <div className="welcome-avatar-ring">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
              <circle cx="12" cy="12" r="10" />
              <path d="M12 8v8M8 12h8" />
            </svg>
          </div>

          <h1 className="welcome-hero-title">Good evening. How can I help you today?</h1>
          <p className="welcome-hero-subtitle">
            Ground your product decisions in insights from 200+ episodes of Lenny's Podcast.
          </p>

          {/* Spacious Centered Input Card */}
          <div className="centered-hero-input-wrapper">
            <div className="chat-input-container hero-input-container">
              <textarea
                ref={textareaRef}
                className="chat-input"
                placeholder="Ask anything about growth, product strategy, or startup metrics..."
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                rows={1}
              />
              <button
                className="send-btn"
                onClick={() => handleSend()}
                disabled={!input.trim() || isStreaming}
                title="Send message"
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                  <line x1="12" y1="19" x2="12" y2="5" />
                  <polyline points="5 12 12 5 19 12" />
                </svg>
              </button>
            </div>
          </div>

          {/* Clean Suggestion Pills */}
          <div className="claude-suggestion-pills">
            {SUGGESTIONS.map((item, idx) => (
              <button
                key={idx}
                className="claude-pill-btn"
                onClick={() => handleSend(item.prompt)}
              >
                <span className="pill-icon">{item.icon}</span>
                <span className="pill-text">{item.label}</span>
              </button>
            ))}
          </div>
        </div>
      ) : (
        <div className="chat-messages">
          {messages.map((msg, idx) => (
            <MessageBubble
              key={msg.id || idx}
              message={msg}
              onViewArtifact={onViewArtifact}
              sources={msg.sources}
              isStreaming={isStreaming && idx === messages.length - 1}
            />
          ))}

          {/* Modern Thinking... Indicator Card */}
          {isWaitingForToken && (
            <div className="message-bubble assistant thinking-bubble">
              <div className="message-avatar assistant-avatar pulse-avatar">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
                  <circle cx="12" cy="12" r="10" />
                  <path d="M12 8v8M8 12h8" />
                </svg>
              </div>
              <div className="message-content-wrapper">
                <div className="claude-thinking-pill">
                  <svg className="thinking-sparkle-icon" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83" />
                  </svg>
                  <span className="thinking-label">Thinking</span>
                  <span className="thinking-dots">
                    <span className="dot d1">.</span>
                    <span className="dot d2">.</span>
                    <span className="dot d3">.</span>
                  </span>
                </div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      )}

      {/* Bottom Floating Input Bar */}
      {!isWelcomeScreen && (
        <div className="chat-input-wrapper">
          <div className="chat-input-container">
            <textarea
              ref={textareaRef}
              className="chat-input"
              placeholder="Ask a follow-up question or request an artifact..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              rows={1}
            />

            {isStreaming ? (
              <button className="stop-btn" onClick={onStopStreaming} title="Stop response">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor">
                  <rect x="4" y="4" width="16" height="16" rx="2" />
                </svg>
              </button>
            ) : (
              <button
                className="send-btn"
                onClick={() => handleSend()}
                disabled={!input.trim()}
                title="Send message"
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                  <line x1="12" y1="19" x2="12" y2="5" />
                  <polyline points="5 12 12 5 19 12" />
                </svg>
              </button>
            )}
          </div>
          <div className="chat-disclaimer">
            Lenny Growth Assistant • Grounded in 200+ podcast transcripts
          </div>
        </div>
      )}
    </div>
  );
}
