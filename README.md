
# Safe AI Coding Assistant Pipeline

A Python MVP for a safe AI coding assistant using LangChain, LangGraph and Streamlit.

## Features

- Debug, code review and code generation workflows
- Input guard and secret/PII redaction
- Versioned prompt templates
- Multi-model execution (Gemini and OpenAI)
- JSON Schema validation
- QA gate with Syntax/Logic classification and Accept/Fix/Reject decision
- Discount business-rule oracle
- JSONL audit trail
- Streamlit web UI
- Mock mode for running without API keys

## Requirements

- Python 3.11+
- API keys for live model execution (Google Gemini and/or OpenAI)

## Setup (Windows PowerShell)

```powershell
cd safe-ai-pipeline
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env`. To test without API keys, keep `MOCK_MODE=true`.

## Run

```powershell
streamlit run app.py
```

Open the URL shown by Streamlit, usually http://localhost:8501.

## Run tests

```powershell
pytest -q
```

## Live model mode

Set `MOCK_MODE=false` and provide one or both keys:

- `GOOGLE_API_KEY`
- `OPENAI_API_KEY`

The app runs whichever providers have credentials. If both are configured, it compares both models.

## Important safety notes

- Do not submit confidential company data or real credentials.
- Redaction is a best-effort pattern-based MVP, not a complete DLP solution.
- The MVP does not execute AI-generated code. Arbitrary code execution requires a properly isolated sandbox.
- QA results are evidence for human review, not a guarantee of correctness.
- The discount oracle currently interprets holiday +5% as **five percentage points**, capped at 18%. Confirm this interpretation with the project owner before treating it as the official business rule.
