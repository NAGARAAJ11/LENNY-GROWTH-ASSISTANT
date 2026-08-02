/**
 * LLMToggle Component — Clean Intelligence Engine Switcher Popover.
 *
 * Features:
 * - Single-click engine switcher trigger button
 * - Clean popover card supporting Ollama, OpenAI, Anthropic Claude, and Gemini
 * - Dynamic model dropdown & API key input fields
 */

import { useState, useEffect, useRef } from 'react';

const PROVIDERS = [
  { id: 'ollama', name: 'Ollama', icon: '🦙', type: 'Local' },
  { id: 'openai', name: 'OpenAI', icon: '🟢', type: 'Cloud' },
  { id: 'anthropic', name: 'Claude', icon: '✨', type: 'Cloud' },
  { id: 'gemini', name: 'Gemini', icon: '♊', type: 'Cloud' },
];

const CLOUD_MODELS = {
  openai: [{ name: 'gpt-4o-mini', label: 'GPT-4o Mini' }, { name: 'gpt-4o', label: 'GPT-4o' }],
  anthropic: [{ name: 'claude-sonnet-4-20250514', label: 'Claude 3.5 Sonnet' }],
  gemini: [{ name: 'gemini-1.5-flash', label: 'Gemini 1.5 Flash' }, { name: 'gemini-1.5-pro', label: 'Gemini 1.5 Pro' }],
};

export default function LLMToggle({ currentConfig, onConfigChange }) {
  const [isOpen, setIsOpen] = useState(false);
  const [status, setStatus] = useState('unknown'); // 'connected' | 'unavailable' | 'unknown'
  const [models, setModels] = useState([]);
  const [config, setConfig] = useState(currentConfig || { provider: 'ollama', model: 'llama3.2:3b' });
  const [apiKeys, setApiKeys] = useState({ openai: '', anthropic: '', gemini: '' });
  const popoverRef = useRef(null);

  const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';

  useEffect(() => {
    fetchConfig();
  }, []);

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (popoverRef.current && !popoverRef.current.contains(e.target)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const fetchConfig = async () => {
    try {
      const resp = await fetch(`${API_BASE}/config`);
      if (resp.ok) {
        const data = await resp.json();
        setConfig({ provider: data.provider, model: data.model });
        setModels(data.available_models || []);
        setStatus(data.status || 'connected');
      }
    } catch {
      setStatus('unavailable');
    }
  };

  const switchProvider = async (provider) => {
    let defaultModel = '';
    if (provider === 'ollama') {
      defaultModel = models.length > 0 ? models[0].name : 'llama3.2:3b';
    } else {
      defaultModel = CLOUD_MODELS[provider]?.[0]?.name || '';
    }

    const currentKey = apiKeys[provider] || '';

    try {
      const body = { provider, model: defaultModel };
      if (currentKey) {
        body.api_key = currentKey;
      }

      const resp = await fetch(`${API_BASE}/config`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });

      if (resp.ok) {
        const data = await resp.json();
        setConfig({ provider: data.provider, model: data.model });
        setStatus('connected');
        if (onConfigChange) {
          onConfigChange({
            provider: data.provider,
            model: data.model,
            apiKeySet: Boolean(currentKey),
          });
        }
      }
    } catch {
      setStatus('unavailable');
    }
  };

  const switchModel = async (model) => {
    try {
      const body = { provider: config.provider, model };
      const currentKey = apiKeys[config.provider] || '';
      if (currentKey) {
        body.api_key = currentKey;
      }

      const resp = await fetch(`${API_BASE}/config`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });

      if (resp.ok) {
        const data = await resp.json();
        setConfig({ provider: data.provider, model: data.model });
        if (onConfigChange) {
          onConfigChange({
            provider: data.provider,
            model: data.model,
            apiKeySet: Boolean(currentKey),
          });
        }
      }
    } catch {
      setStatus('unavailable');
    }
  };

  const currentProviderObj = PROVIDERS.find((p) => p.id === config.provider) || PROVIDERS[0];

  return (
    <div className="llm-selector-wrapper" ref={popoverRef}>
      {/* Trigger Button */}
      <button
        className="llm-selector-trigger"
        onClick={() => setIsOpen(!isOpen)}
        title="Switch Intelligence Engine"
      >
        <span className="provider-icon">{currentProviderObj.icon}</span>
        <div className="provider-details">
          <span className="provider-name">{currentProviderObj.name}</span>
          <span className="model-name">{config.model || 'Select Model'}</span>
        </div>
        <svg
          className={`chevron-icon ${isOpen ? 'open' : ''}`}
          width="12"
          height="12"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
        >
          <polyline points="6 9 12 15 18 9" />
        </svg>
      </button>

      {/* Popover Menu */}
      {isOpen && (
        <div className="llm-selector-popover">
          <div className="popover-header">
            <span className="popover-title">Select Intelligence Engine</span>
          </div>

          <div className="provider-grid">
            {PROVIDERS.map((p) => {
              const isSelected = config.provider === p.id;
              return (
                <div
                  key={p.id}
                  className={`provider-card ${isSelected ? 'active' : ''}`}
                  onClick={() => switchProvider(p.id)}
                >
                  <span className="card-icon">{p.icon}</span>
                  <div className="card-text">
                    <span className="card-title">{p.name}</span>
                    <span className="card-badge">{p.type}</span>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Model Selector Dropdown */}
          <div className="model-options-section">
            <label className="section-label">Model Architecture</label>
            {config.provider === 'ollama' ? (
              <select
                className="model-select"
                value={config.model}
                onChange={(e) => switchModel(e.target.value)}
              >
                {models.length > 0 ? (
                  models.map((m) => (
                    <option key={m.name} value={m.name}>
                      {m.name}
                    </option>
                  ))
                ) : (
                  <option value="llama3.2:3b">llama3.2:3b</option>
                )}
              </select>
            ) : (
              <select
                className="model-select"
                value={config.model}
                onChange={(e) => switchModel(e.target.value)}
              >
                {(CLOUD_MODELS[config.provider] || []).map((m) => (
                  <option key={m.name} value={m.name}>
                    {m.label}
                  </option>
                ))}
              </select>
            )}
          </div>

          {/* API Key Input for Cloud Providers */}
          {config.provider !== 'ollama' && (
            <div className="api-key-section">
              <label className="section-label">API Key (Optional / Environment Fallback)</label>
              <input
                type="password"
                className="api-key-input"
                placeholder="sk-..."
                value={apiKeys[config.provider] || ''}
                onChange={(e) =>
                  setApiKeys({ ...apiKeys, [config.provider]: e.target.value })
                }
              />
              <span className="key-notice-pill">✓ System key active if left empty</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
