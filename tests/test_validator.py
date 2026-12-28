
from src.validator.json_validator import validate_response

def test_valid_response():
    payload = {
        "task_type": "debug",
        "summary": "A summary",
        "analysis": "Analysis",
        "findings": [],
        "suggestions": [],
        "decision": "FIX"
    }
    assert validate_response(payload)["valid"]

def test_missing_required_field():
    assert not validate_response({"task_type": "debug"})["valid"]

def test_invalid_enum():
    payload = {
        "task_type": "debug", "summary": "x", "analysis": "x",
        "findings": [], "suggestions": [], "decision": "MAYBE"
    }
    assert not validate_response(payload)["valid"]
