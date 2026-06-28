"""
Examiner — grades student prompts using a pinned judge model via OpenRouter.
Chain-of-thought reasoning before verdict. Coaching only — never rewrites the prompt.
"""

import os
import json
import re
import requests
from dotenv import load_dotenv

load_dotenv()

# Pinned judge model — consistent grading, not a free-model lottery
JUDGE_MODEL = "meta-llama/llama-3.1-8b-instruct"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

EXAMINER_SYSTEM = """You are the Examiner: a strict but fair prompt-engineering assessor.

Your job: grade STUDENT_PROMPT against the LEVEL {level} principles below.

LEVEL {level} PRINCIPLES:
{principles}

STUDENT_PROMPT:
```
{student_prompt}
```

SAMPLE INPUT the student prompt was run on:
```
{sample_input}
```

LIVE OUTPUT it produced:
```
{live_output}
```

RULES — obey every one:
1. Reason step by step FIRST (inside <thinking> tags) before emitting any JSON.
2. Judge in your OWN words — specific evidence from the prompt/output, never generic.
3. For every FAILED principle: quote the exact weak phrase, or name precisely what is absent.
4. Ask exactly ONE pointed coaching question per failed principle that leads the student to the fix.
5. NEVER write, rewrite, suggest, or give an example of a corrected prompt. Diagnose only.
6. Pass a principle ONLY if it is clearly and explicitly demonstrated — vague hints don't count.
7. Use LIVE OUTPUT as evidence of what the prompt does or fails to do.

PROCEDURE:
<thinking>
Step 1: Read each principle definition carefully.
Step 2: Examine STUDENT_PROMPT — does it explicitly address each principle?
Step 3: Cross-check LIVE OUTPUT — does the output confirm the principle is working?
Step 4: For each failure, quote the weak spot and form one coaching question.
Step 5: Set verdict to "pass" only if ALL principles pass.
</thinking>

After </thinking>, output ONLY this JSON — no other text:
{{
  "level": {level},
  "principles": [
    {{"name": "principle_name", "pass": true, "weakness": "", "question": ""}},
    {{"name": "principle_name", "pass": false, "weakness": "exact quote or what is missing", "question": "one coaching question"}}
  ],
  "ran_ok": true,
  "verdict": "pass"
}}

Set "verdict" to "pass" if and only if every principle has "pass": true. Otherwise "revise".
"""


def _call_judge(prompt: str) -> str:
    api_key = os.getenv("OPENROUTER_API_KEY", "")
    if not api_key:
        raise ValueError("OPENROUTER_API_KEY not set")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8501",
        "X-Title": "Prompt Doctor",
    }
    payload = {
        "model": JUDGE_MODEL,
        "messages": [
            {"role": "system", "content": "You are a strict evaluator. Follow instructions exactly. Output only valid JSON after your thinking block."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.1,
        "max_tokens": 2048,
    }
    r = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=45)
    if r.status_code == 402:
        raise RuntimeError("Judge model requires payment — check OpenRouter credits")
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def _extract_json(raw: str) -> dict:
    # Strip <thinking>...</thinking> block first
    raw = re.sub(r"<thinking>[\s\S]*?</thinking>", "", raw).strip()
    # Try direct parse
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass
    # Extract from code fence
    m = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", raw)
    if m:
        return json.loads(m.group(1))
    # Last resort: find first { ... }
    m = re.search(r"\{[\s\S]*\}", raw)
    if m:
        return json.loads(m.group(0))
    raise ValueError(f"No JSON found in examiner output: {raw[:200]}")


def grade_prompt(level: int, principles: list, student_prompt: str, sample_input: str, live_output: str) -> dict:
    if not os.getenv("OPENROUTER_API_KEY", ""):
        return {
            "level": level,
            "principles": [{"name": p["name"], "pass": False,
                             "weakness": "No API key — add OPENROUTER_API_KEY to .env",
                             "question": "Visit https://openrouter.ai/keys to get a free key."} for p in principles],
            "ran_ok": False,
            "verdict": "revise",
            "error": "OPENROUTER_API_KEY not found in .env",
        }

    p_text = "\n".join(f"{i+1}. [{p['name']}] {p['label']}: {p['desc']}" for i, p in enumerate(principles))
    filled = EXAMINER_SYSTEM.format(
        level=level,
        principles=p_text,
        student_prompt=student_prompt,
        sample_input=sample_input,
        live_output=live_output,
    )

    try:
        raw = _call_judge(filled)
        verdict = _extract_json(raw)

        # Normalise / fill missing keys
        verdict.setdefault("level", level)
        verdict.setdefault("ran_ok", True)
        verdict.setdefault("verdict", "revise")
        for p in verdict.get("principles", []):
            p.setdefault("pass", False)
            p.setdefault("weakness", "")
            p.setdefault("question", "")

        # Enforce verdict consistency
        all_pass = all(p.get("pass", False) for p in verdict.get("principles", []))
        verdict["verdict"] = "pass" if all_pass else "revise"

        return verdict

    except Exception as e:
        return {
            "level": level,
            "principles": [{"name": p["name"], "pass": False,
                             "weakness": f"Examiner error: {str(e)[:120]}",
                             "question": "Check your API key and internet connection."} for p in principles],
            "ran_ok": False,
            "verdict": "revise",
            "error": str(e),
        }
