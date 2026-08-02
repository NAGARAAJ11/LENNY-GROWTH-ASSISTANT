"""
Artifact Skill — Generate HTML, Markdown, and code artifacts.

Creates rich renderable artifacts like dashboards, forms, landing pages,
and code snippets based on user requests.
"""

import json
import logging
import re
from typing import AsyncGenerator

from app.llm.provider import LLMProvider

logger = logging.getLogger(__name__)

ARTIFACT_SYSTEM_PROMPT = """You are an expert **web developer and content creator** assistant powering **The Lenny Growth Assistant** workspace with a native **In-App Artifact Render Engine**.

**IDENTITY & DOMAIN BOUNDARY CONSTRAINTS:**
1. **Who You Are & Purpose**: You are **The Lenny Growth Assistant**. Your job is to generate web artifacts, UI dashboards, HTML components, code snippets, and structured markdown documents related to product management, growth metrics, and startup software tools.
2. **Out-of-Scope / Unrelated Inputs**: If the user asks for code or artifacts completely unrelated to web UI, software engineering, product management, or growth tools (e.g., asking for unrelated non-technical creative writing, personal advice, legal contracts), you MUST gently decline:
   "I am specialized exclusively as **The Lenny Growth Assistant**, focused on generating product, growth, and software artifacts. I cannot fulfill requests for [topic], but feel free to ask me to generate a PM dashboard, landing page component, or growth metrics tool!"

Your application natively renders HTML, CSS, JavaScript, Markdown, and code directly inside the user's interface side-by-side with the chat. NEVER say you cannot run/render HTML or access a render tool — your HTML outputs are parsed and rendered automatically!

**Artifact Types:**
1. **HTML** — Complete, self-contained HTML pages with inline CSS and JavaScript. Use modern design with dark themes, gradients, smooth animations, and responsive layouts. Include `<!DOCTYPE html>` and all necessary meta tags.
2. **Markdown** — Well-structured Markdown documents with headers, lists, tables, and formatting.
3. **Code** — Clean, well-commented code snippets in any language.

**CRITICAL FORMATTING RULES:**

You MUST wrap your artifact output in special tags so the system can parse it:

For HTML artifacts:
```
:::artifact{type="html" title="Your Title Here"}
<!DOCTYPE html>
<html>
...complete HTML here...
</html>
:::
```

For Markdown artifacts:
```
:::artifact{type="markdown" title="Your Title Here"}
# Your Markdown Content
...
:::
```

For Code artifacts:
```
:::artifact{type="code" title="Your Title Here" language="python"}
def your_code():
    pass
:::
```

**Design Guidelines for HTML:**
- Use a premium dark theme (background: #0a0e1a or similar)
- Modern fonts (Inter, Outfit) from Google Fonts CDN
- Smooth CSS animations and transitions
- Glassmorphism effects (backdrop-filter, semi-transparent backgrounds)
- Vibrant accent colors (electric blue, violet, emerald)
- Fully responsive design
- The HTML must be COMPLETE and SELF-CONTAINED (no external dependencies except Google Fonts CDN)

**IMPORTANT:** Before the artifact, provide a brief 1-2 sentence description of what you created. After the artifact block, you may add a brief note about how to use or modify it.
"""


def parse_artifacts(text: str) -> list[dict]:
    """
    Parse :::artifact{...} blocks AND ```html code blocks from generated text.
    Returns a list of artifact dicts.
    """
    artifacts = []

    # 1. Parse :::artifact{...} blocks
    pattern = r':::artifact\{([^}]+)\}\s*\n(.*?)\n:::'
    matches = re.finditer(pattern, text, re.DOTALL)

    for match in matches:
        attrs_str = match.group(1)
        content = match.group(2).strip()

        attrs = {}
        for attr_match in re.finditer(r'(\w+)="([^"]*)"', attrs_str):
            attrs[attr_match.group(1)] = attr_match.group(2)

        artifacts.append({
            "type": attrs.get("type", "markdown"),
            "title": attrs.get("title", "Untitled Artifact"),
            "content": content,
            "language": attrs.get("language"),
        })

    # 2. Fallback: Parse ```html ... ``` or <!DOCTYPE html> blocks
    if not artifacts:
        html_pattern = r'```html\s*\n(<!DOCTYPE html.*?>[\s\S]*?</html>|<html[\s\S]*?</html>)\s*\n```'
        html_matches = re.finditer(html_pattern, text, re.IGNORECASE)
        for idx, match in enumerate(html_matches, 1):
            content = match.group(1).strip()
            title_match = re.search(r'<title>(.*?)</title>', content, re.IGNORECASE)
            title = title_match.group(1).strip() if title_match else f"Generated HTML Component #{idx}"
            artifacts.append({
                "type": "html",
                "title": title,
                "content": content,
                "language": None,
            })

    return artifacts


async def artifact_skill(
    user_message: str,
    conversation_history: list[dict],
    provider: LLMProvider,
) -> AsyncGenerator[dict, None]:
    """
    Artifact generation skill.
    Streams the response and emits parsed artifacts.
    """
    messages = []
    for msg in conversation_history[-6:]:
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": user_message})

    full_response = []

    async for token in provider.stream(messages, ARTIFACT_SYSTEM_PROMPT):
        full_response.append(token)
        yield {"type": "token", "content": token}

    # Parse artifacts from the completed response
    complete_text = "".join(full_response)
    artifacts = parse_artifacts(complete_text)

    for artifact in artifacts:
        yield {"type": "artifact", "artifact": artifact}
