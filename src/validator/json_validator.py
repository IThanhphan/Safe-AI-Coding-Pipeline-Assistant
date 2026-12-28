
import json
from pathlib import Path
from jsonschema import Draft202012Validator

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "schemas" / "ai_response.schema.json"

def validate_response(raw_or_parsed) -> dict:
    try:
        data = raw_or_parsed if isinstance(raw_or_parsed, dict) else json.loads(raw_or_parsed)
    except Exception as exc:
        return {"valid": False, "errors": [f"JSON syntax error: {exc}"], "data": None}

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    errors = sorted(Draft202012Validator(schema).iter_errors(data), key=lambda e: list(e.path))
    return {
        "valid": not errors,
        "errors": [f"{'/'.join(map(str, e.path)) or '<root>'}: {e.message}" for e in errors],
        "data": data if not errors else None,
    }
