"""
API Verification Tool for Lenny Growth Assistant
===================================================

Tests connection and validity for:
1. Google Gemini API (Cloud)
2. Local Ollama Instance (Local)

Run with:
  python test_api_keys.py
"""

import sys
import os
import time
from pathlib import Path

# Fix Windows console encoding if needed
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

# Load .env variables
env_file = Path(__file__).parent / ".env"
env_vars = {}
if env_file.exists():
    with open(env_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, val = line.split("=", 1)
                env_vars[key.strip()] = val.strip()

gemini_key = env_vars.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY", "")

print("=" * 65)
print("  Lenny Growth Assistant -- LLM Verification Tool")
print("=" * 65)
print()


# ── 1. Test Google Gemini API ──────────────────────────────────────
print("1. Testing Google Gemini API (Cloud)...")
if not gemini_key or gemini_key.startswith("your_"):
    print("   [INFO] GEMINI_API_KEY is not set in .env")
else:
    try:
        from google import genai
        client = genai.Client(api_key=gemini_key)
        start_time = time.time()
        
        response = client.models.generate_content(
            model="gemini-2.5-flash-lite",
            contents="Reply with 'Gemini OK'",
        )
        elapsed = time.time() - start_time
        reply = response.text.strip()
        print(f"   [SUCCESS] Google Gemini API is WORKING! (Response time: {elapsed:.2f}s)")
        print(f"      Response: \"{reply}\"")
        print(f"      Model used: gemini-2.5-flash-lite (Free Tier)")
    except Exception as e:
        err_msg = str(e)
        print(f"   [FAILED] Google Gemini API Error: {err_msg}")
        if "API_KEY_INVALID" in err_msg or "400" in err_msg:
            print("      --> Cause: The Gemini API key is invalid.")
            print("      --> Fix: Generate a key at https://aistudio.google.com/app/apikey")
        elif "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg or "ResourceExhausted" in err_msg:
            print("      --> Cause: Gemini API rate limit or daily quota reached (Free Tier).")
            print("      --> Fix: Wait 30-60 seconds for free tier rate limit to reset.")

print()


# ── 2. Test Local Ollama Instance ─────────────────────────────────
print("2. Testing Local Ollama Instance...")
try:
    import urllib.request
    import json
    
    url = "http://localhost:11434/api/tags"
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=3) as resp:
        data = json.loads(resp.read().decode())
        models = [m.get("name") for m in data.get("models", [])]
        print(f"   [SUCCESS] Ollama is RUNNING locally on http://localhost:11434")
        print(f"      Installed Models: {', '.join(models) if models else 'None'}")
except Exception as e:
    print("   [INFO] Ollama is NOT running locally or unreachable on http://localhost:11434")

print()
print("=" * 65)
print("  Verification complete!")
print("=" * 65)
