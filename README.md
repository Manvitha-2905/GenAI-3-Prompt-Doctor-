# Prompt Doctor

The escalating prompt dojo — you write the prompts; an AI examiner decides when you've earned the next level.

## Setup

### 1. Install dependencies
```bash
pip install streamlit requests python-dotenv
```

### 2. Get an API key
1. Go to https://openrouter.ai/keys
2. Create a free account and generate a key
3. Create a `.env` file in the project folder:
```
OPENROUTER_API_KEY=sk-or-v1-your-key-here
```

## Run

```bash
streamlit run app.py
```

Opens at **http://localhost:8501**

## Project structure

```
TechVest-2/
├── app.py        # Streamlit UI — domain picker + prompt editor + verdict panel
├── levels.py     # 5-level ladder definitions + domain-specific sample inputs
├── examiner.py   # Examiner prompt + grading call (the heart of the app)
├── runner.py     # Runs your prompt on the sample input via OpenRouter
└── .env          # OPENROUTER_API_KEY=...
```

## How it works

1. Pick a domain (Healthcare, Legal, Software Dev, etc.)
2. Read the level's task and principles
3. Write a prompt in the editor
4. Click **Run & Evaluate** — your prompt runs on the sample input, then the AI examiner grades it
5. Fix what the examiner flags and resubmit
6. Pass all principles → advance to the next level

## The 5 levels

| Level | Name | What to add |
|-------|------|-------------|
| 1 | Basic | Clear role + complete instruction |
| 2 | Structured | Explicit JSON output schema |
| 3 | Few-Shot | Worked examples covering edge cases |
| 4 | Reasoning | Chain-of-thought on a complex task |
| 5 | Robust | Defensive constraints against adversarial input |

## Stretch goal — Temperature Lab

Expand the **Temperature Lab** panel to run your prompt at 0.0, 0.3, 0.7, or 1.0 and observe how non-determinism affects output.
