# Lenny Growth Assistant — Design System (ChatGPT & Claude Inspired UI)

## Visual Identity & Design Philosophy

The application features a sleek dark mode design inspired by **ChatGPT** and **Claude AI**:
1. **ChatGPT Top Engine Selector**: A popover dropdown allowing instant switching between Ollama, OpenAI, Anthropic Claude, and Gemini with active model indicators.
2. **Claude Hero Welcome Screen**: Centered avatar badge, friendly greeting prompt, and 4 categorized prompt suggestion cards with hover elevation.
3. **Claude Artifact Split-Pane**: Dynamic slide-in side panel with Preview and Code tabs, live HTML iframe sandboxing, and full-screen toggle.
4. **ChatGPT Floating Input Bar**: Rounded pill input wrapper with auto-resizing text area, active engine badge, and action icons.

### Color Palette

| Token | Value | Usage |
|-------|-------|-------|
| `--bg-primary` | `#111318` | Main workspace background |
| `--bg-secondary` | `#181b22` | Sidebar & panel surfaces |
| `--bg-tertiary` | `#20242e` | Cards & inputs |
| `--bg-card` | `#1c202a` | Message bubbles & cards |
| `--accent-cyan` | `#38bdf8` | Primary accent highlight |
| `--accent-blue` | `#3b82f6` | CTA buttons & user bubble gradient |
| `--accent-violet` | `#8b5cf6` | Secondary accent |
| `--accent-emerald` | `#10b981` | Success / status badges |

---

## Component Hierarchy

```
App (3-column layout)
├── Sidebar (ChatGPT / Claude Navigation)
│   ├── Brand Logo & Title
│   ├── New Chat CTA Button
│   ├── Search Filter Bar
│   ├── Date Grouped Session List (Today, Previous 7 Days, Older)
│   └── Footer Multi-Model Selector
├── Chat Panel (Main Conversational Workspace)
│   ├── Top Header Bar (Title & Engine Selector Dropdown)
│   ├── Chat Messages Feed
│   │   ├── Claude Hero Welcome Screen (Category Prompt Cards)
│   │   ├── User Bubble (Avatar & Gradient Pill)
│   │   └── Assistant Bubble (Avatar, Markdown, Artifact Cards, Citations)
│   └── Floating Input Pill Bar (Auto-resize textarea & Send/Stop button)
└── Artifact Viewer (Claude Split-Pane)
    ├── Header (Type Badge, Title, Preview/Code Tabs, Copy, Fullscreen, Close)
    └── Content Pane (Live HTML Iframe, Markdown, Code Syntax Highlighter)
```


## Responsive Breakpoints

| Breakpoint | Behavior |
|------------|----------|
| `> 1024px` | Full 3-column layout |
| `768-1024px` | Artifact overlays, sidebar persists |
| `< 768px` | Sidebar collapses, artifact fullscreen |

## Accessibility

- Keyboard navigation: Enter to send, Shift+Enter for newline
- ARIA labels on all interactive elements
- Focus-visible styles for keyboard users
- Color contrast ratio ≥ 4.5:1 for text
- Unique IDs on all interactive elements for testing
