"""
Runner - executes prompts via OpenRouter. Uses verified working free models.
"""

import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

# Verified working models on OpenRouter (tested 2025-06-25)
FREE_MODELS = [
    "meta-llama/llama-3.1-8b-instruct",     # ✅ FREE + works
    "meta-llama/llama-3.2-3b-instruct",     # ✅ FREE + works
    "meta-llama/llama-3.2-1b-instruct",     # ✅ FREE + works
]
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


def _call(model, messages, temperature=0.3, timeout=30) -> dict:
    api_key = os.getenv("OPENROUTER_API_KEY", "")
    if not api_key:
        return {"success": False, "error": "OPENROUTER_API_KEY not set"}

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8501",
        "X-Title": "Prompt Doctor",
    }
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": 1024,
    }
    try:
        r = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=timeout)
        if r.status_code == 402:
            return {"success": False, "error": "payment_required"}
        r.raise_for_status()
        data = r.json()
        content = data["choices"][0]["message"]["content"]
        return {"success": True, "output": content, "model": model}
    except requests.Timeout:
        return {"success": False, "error": "timeout"}
    except Exception as e:
        return {"success": False, "error": str(e)[:200]}


def run_prompt(student_prompt: str, sample_input: str, temperature: float = 0.3) -> dict:
    """Run the student prompt on sample input, trying verified free models."""
    messages = [
        {"role": "system", "content": student_prompt},
        {"role": "user", "content": sample_input},
    ]

    if not os.getenv("OPENROUTER_API_KEY", ""):
        return {
            "success": False,
            "error": (
                "No API key found.\n\n"
                "1. Go to https://openrouter.ai/keys\n"
                "2. Create a free account & get a key\n"
                "3. Paste in .env as: OPENROUTER_API_KEY=sk-or-v1-...\n"
                "App uses only free models — no payment needed."
            ),
        }

    last_err = ""
    for model in FREE_MODELS:
        result = _call(model, messages, temperature=temperature)
        if result["success"]:
            return result
        last_err = f"{model}: {result.get('error', '?')}"

    return {
        "success": False,
        "error": f"All models failed. Last: {last_err}",
    }