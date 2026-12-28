
import json
import os
import re
from typing import Any

def _extract_json(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        value = json.loads(cleaned)
        if isinstance(value, dict):
            return value
    except json.JSONDecodeError:
        pass
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start >= 0 and end > start:
        value = json.loads(cleaned[start:end + 1])
        if isinstance(value, dict):
            return value
    raise ValueError("Model response does not contain a valid JSON object.")

def _mock_response(task_type: str, request_text: str) -> str:
    payload = {
        "task_type": task_type,
        "summary": "Mock response: pipeline wiring is working.",
        "analysis": "This is deterministic mock output. Configure API keys and disable mock mode for real model inference.",
        "findings": [],
        "suggestions": ["Configure a live model provider to obtain a real analysis."],
        "code": "" if task_type != "generate" else "# Mock generated code",
        "decision": "FIX",
    }
    return json.dumps(payload, ensure_ascii=False)

def run_models(prompt: str, task_type: str, request_text: str, mock_mode: bool = False) -> list[dict[str, Any]]:
    if mock_mode:
        return [{
            "provider": "mock",
            "model": "mock-model",
            "raw_output": _mock_response(task_type, request_text),
            "parsed": _extract_json(_mock_response(task_type, request_text)),
            "error": None,
        }]

    results = []
    google_key = os.getenv("GOOGLE_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY")

    if google_key:
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            llm = ChatGoogleGenerativeAI(
                model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                google_api_key=google_key,
                temperature=0,
            )
            response = llm.invoke(prompt)
            raw = response.content if isinstance(response.content, str) else str(response.content)
            results.append({
                "provider": "google",
                "model": os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                "raw_output": raw,
                "parsed": _extract_json(raw),
                "error": None,
            })
        except Exception as exc:
            results.append({"provider": "google", "model": os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"), "raw_output": "", "parsed": None, "error": str(exc)})

    if openai_key:
        try:
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                api_key=openai_key,
                temperature=0,
            )
            response = llm.invoke(prompt)
            raw = response.content if isinstance(response.content, str) else str(response.content)
            results.append({
                "provider": "openai",
                "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                "raw_output": raw,
                "parsed": _extract_json(raw),
                "error": None,
            })
        except Exception as exc:
            results.append({"provider": "openai", "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"), "raw_output": "", "parsed": None, "error": str(exc)})

    if not results:
        raise RuntimeError("No model credentials found. Add GOOGLE_API_KEY or OPENAI_API_KEY, or enable mock mode.")
    return results
