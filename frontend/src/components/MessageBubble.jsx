/**
 * MessageBubble Component — Refined Text Generation & Pulsing Cursor.
 */

import { useState, useMemo } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';

export default function MessageBubble({ message, onViewArtifact, sources, isStreaming }) {
  const [showSources, setShowSources] = useState(false);
  const isUser = message.role === 'user';
  const hasArtifacts = message.artifacts && message.artifacts.length > 0;

  const displayContent = useMemo(() => {
    let content = message.content || '';
    content = content.replace(/:::artifact\{[^}]*\}[\s\S]*?:::/g, '').trim();
    return content;
  }, [message.content]);

  return (
    <div className={`message-bubble ${isUser ? 'user' : 'assistant'} ${isStreaming ? 'streaming-active' : ''}`}>
      {!isUser && (
        <div className="message-avatar assistant-avatar" title="Lenny Assistant">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
            <circle cx="12" cy="12" r="10" />
            <path d="M12 8v8M8 12h8" />
          </svg>
        </div>
      )}

      <div className="message-content-wrapper">
        <div className={`message-content ${isUser ? 'user-content' : 'assistant-content'}`}>
          {isUser ? (
            <p className="user-message-text">{displayContent}</p>
          ) : (
            <>
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  code({ node, inline, className, children, ...props }) {
                    const match = /language-(\w+)/.exec(className || '');
                    return !inline && match ? (
                      <div className="code-block-wrapper">
                        <div className="code-block-header">
                          <span className="code-lang">{match[1]}</span>
                          <button
                            className="code-copy-btn"
                            onClick={() =>
                              navigator.clipboard.writeText(String(children))
                            }
                          >
                            Copy
                          </button>
                        </div>
                        <SyntaxHighlighter
                          style={oneDark}
                          language={match[1]}
                          PreTag="div"
                          customStyle={{
                            margin: 0,
                            borderRadius: '0 0 8px 8px',
                            fontSize: '0.85rem',
                            maxWidth: '100%',
                            overflowX: 'auto',
                          }}
                          {...props}
                        >
                          {String(children).replace(/\n$/, '')}
                        </SyntaxHighlighter>
                      </div>
                    ) : (
                      <code className="inline-code" {...props}>
                        {children}
                      </code>
                    );
                  },
                  table({ children }) {
                    return (
                      <div className="table-wrapper">
                        <table>{children}</table>
                      </div>
                    );
                  },
                }}
              >
                {displayContent}
              </ReactMarkdown>
              {isStreaming && <span className="streaming-cursor">▋</span>}
            </>
          )}
        </div>

        {hasArtifacts && (
          <div className="inline-artifacts-container">
            {message.artifacts.map((artifact, idx) => (
              <div key={idx} className="inline-artifact-card" onClick={() => onViewArtifact(artifact)}>
                <div className="inline-artifact-info">
                  <span className="inline-artifact-icon">
                    {artifact.type === 'html' ? '🌐' : artifact.type === 'code' ? '💻' : '📄'}
                  </span>
                  <div className="inline-artifact-details">
                    <span className="inline-artifact-title">
                      {artifact.title || 'Untitled Artifact'}
                    </span>
                    <span className="inline-artifact-type">
                      Click to view {artifact.type.toUpperCase()} artifact
                    </span>
                  </div>
                </div>

                <div className="inline-artifact-cta">
                  <span>View</span>
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <line x1="5" y1="12" x2="19" y2="12" />
                    <polyline points="12 5 19 12 12 19" />
                  </svg>
                </div>
              </div>
            ))}
          </div>
        )}

        {!isUser && sources && sources.length > 0 && (
          <div className="message-sources">
            <button
              className="sources-toggle"
              onClick={() => setShowSources(!showSources)}
            >
              <span>{sources.length} transcript source{sources.length > 1 ? 's' : ''}</span>
            </button>
            {showSources && (
              <ul className="sources-list">
                {sources.map((src, i) => (
                  <li key={i} className="source-item">
                    <span className="source-number">{i + 1}.</span>
                    <span>{src}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>

      {isUser && (
        <div className="message-avatar user-avatar" title="You">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
            <circle cx="12" cy="7" r="4" />
          </svg>
        </div>
      )}
    </div>
  );
}
