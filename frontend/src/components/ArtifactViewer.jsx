/**
 * ArtifactViewer Component — Exact Pixel-Accurate Claude Artifact Side Panel.
 *
 * Features:
 * - 50% split panel sliding in from the right
 * - Tab bar for Preview vs Code
 * - Sandboxed HTML iframe rendering for live interactive web components
 * - Clean Markdown & Syntax Highlighting
 * - Fullscreen toggle mode
 */

import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';

export default function ArtifactViewer({ artifact, onClose }) {
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [activeTab, setActiveTab] = useState('preview');
  const [copied, setCopied] = useState(false);

  if (!artifact) return null;

  const handleCopy = () => {
    navigator.clipboard.writeText(artifact.content || '');
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const renderPreview = () => {
    switch (artifact.type) {
      case 'html':
        return (
          <div className="artifact-iframe-wrapper">
            <iframe
              srcDoc={artifact.content}
              title={artifact.title || 'HTML Artifact'}
              className="artifact-iframe"
              sandbox="allow-scripts allow-same-origin allow-modals"
            />
          </div>
        );

      case 'markdown':
        return (
          <div className="artifact-markdown">
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                code({ node, inline, className, children, ...props }) {
                  const match = /language-(\w+)/.exec(className || '');
                  return !inline && match ? (
                    <SyntaxHighlighter
                      style={oneDark}
                      language={match[1]}
                      PreTag="div"
                      customStyle={{ borderRadius: '8px', fontSize: '0.85rem' }}
                      {...props}
                    >
                      {String(children).replace(/\n$/, '')}
                    </SyntaxHighlighter>
                  ) : (
                    <code className="inline-code" {...props}>
                      {children}
                    </code>
                  );
                },
              }}
            >
              {artifact.content || ''}
            </ReactMarkdown>
          </div>
        );

      case 'code':
        return (
          <div className="artifact-code">
            <SyntaxHighlighter
              style={oneDark}
              language={artifact.language || 'javascript'}
              showLineNumbers
              customStyle={{
                margin: 0,
                borderRadius: '8px',
                fontSize: '0.85rem',
                maxHeight: '100%',
              }}
            >
              {artifact.content || ''}
            </SyntaxHighlighter>
          </div>
        );

      default:
        return (
          <div className="artifact-markdown">
            <pre>{artifact.content}</pre>
          </div>
        );
    }
  };

  return (
    <div
      className={`artifact-viewer ${isFullscreen ? 'fullscreen' : ''}`}
      id="artifact-viewer"
    >
      {/* Header Bar */}
      <div className="artifact-header">
        <div className="artifact-header-left">
          <span className="artifact-type-badge">
            {artifact.type === 'html'
              ? '🌐 Live UI'
              : artifact.type === 'code'
              ? '💻 Code'
              : '📄 Markdown'}
          </span>
          <h3 className="artifact-title">{artifact.title || 'Untitled Artifact'}</h3>
        </div>

        <div className="artifact-header-actions">
          {/* Preview vs Code Tab Switcher */}
          <div className="artifact-tabs">
            <button
              className={`artifact-tab ${activeTab === 'preview' ? 'active' : ''}`}
              onClick={() => setActiveTab('preview')}
            >
              Preview
            </button>
            <button
              className={`artifact-tab ${activeTab === 'source' ? 'active' : ''}`}
              onClick={() => setActiveTab('source')}
            >
              Code
            </button>
          </div>

          <button
            className="artifact-action-btn"
            onClick={handleCopy}
            title="Copy content"
          >
            {copied ? '✓ Copied' : 'Copy'}
          </button>

          <button
            className="artifact-action-btn"
            onClick={() => setIsFullscreen(!isFullscreen)}
            title={isFullscreen ? 'Exit fullscreen' : 'Fullscreen'}
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              {isFullscreen ? (
                <>
                  <polyline points="4 14 10 14 10 20" />
                  <polyline points="20 10 14 10 14 4" />
                  <line x1="14" y1="10" x2="21" y2="3" />
                  <line x1="3" y1="21" x2="10" y2="14" />
                </>
              ) : (
                <>
                  <polyline points="15 3 21 3 21 9" />
                  <polyline points="9 21 3 21 3 15" />
                  <line x1="21" y1="3" x2="14" y2="10" />
                  <line x1="3" y1="21" x2="10" y2="14" />
                </>
              )}
            </svg>
          </button>

          <button
            className="artifact-close-btn"
            onClick={onClose}
            title="Close"
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>
      </div>

      {/* Content */}
      <div className="artifact-body">
        {activeTab === 'preview' ? (
          renderPreview()
        ) : (
          <div className="artifact-source">
            <SyntaxHighlighter
              style={oneDark}
              language={
                artifact.type === 'html'
                  ? 'html'
                  : artifact.type === 'code'
                  ? artifact.language || 'javascript'
                  : 'markdown'
              }
              showLineNumbers
              customStyle={{
                margin: 0,
                borderRadius: '8px',
                fontSize: '0.85rem',
                height: '100%',
              }}
            >
              {artifact.content || ''}
            </SyntaxHighlighter>
          </div>
        )}
      </div>
    </div>
  );
}
