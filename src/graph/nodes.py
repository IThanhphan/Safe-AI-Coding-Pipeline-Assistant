
from uuid import uuid4

from src.guard.input_guard import check_input
from src.redact.redactor import redact_text
from src.prompt.prompt_builder import build_prompt
from src.runner.model_runner import run_models
from src.validator.json_validator import validate_response
from src.qa.qa_gate import evaluate_qa
from src.audit.audit_logger import write_audit

def guard_node(state):
    result = check_input(state.get("request_text", ""))
    if not result.allowed:
        return {"blocked": True, "blocked_reason": result.reason, "errors": [result.reason]}
    return {"blocked": False}

def redact_node(state):
    sanitized, events = redact_text(state["request_text"])
    return {"sanitized_input": sanitized, "redaction_events": events}

def prompt_node(state):
    prompt, version = build_prompt(state["task_type"], state.get("language", "Other"), state["sanitized_input"])
    return {"prompt": prompt, "prompt_version": version}

def model_node(state):
    results = run_models(
        state["prompt"],
        state["task_type"],
        state["sanitized_input"],
        state.get("mock_mode", False),
    )
    return {"model_results": results}

def validation_node(state):
    validations = []
    for result in state.get("model_results", []):
        validation = validate_response(result.get("parsed") if result.get("parsed") is not None else result.get("raw_output", ""))
        validations.append({
            "provider": result.get("provider"),
            "model": result.get("model"),
            **validation,
        })
    return {"validation_results": validations}

def qa_node(state):
    qa_results = []
    for model, validation in zip(state.get("model_results", []), state.get("validation_results", [])):
        qa_results.append({
            "provider": model.get("provider"),
            "model": model.get("model"),
            **evaluate_qa(validation, validation.get("data"), model.get("error")),
        })
    return {"qa_results": qa_results}

def audit_node(state):
    run_id = f"RUN-{uuid4().hex[:10].upper()}"
    record = {
        "run_id": run_id,
        "task_type": state.get("task_type"),
        "prompt_version": state.get("prompt_version"),
        "models": [
            {"provider": x.get("provider"), "model": x.get("model"), "error": x.get("error")}
            for x in state.get("model_results", [])
        ],
        "redaction_events": state.get("redaction_events", []),
        "decisions": [
            {"provider": x.get("provider"), "model": x.get("model"), "decision": x.get("decision")}
            for x in state.get("qa_results", [])
        ],
        "human_modified": None,
        "attribution_note": "Human modification tracking is not yet connected in this MVP."
    }
    write_audit(record)
    return {"run_id": run_id}

def blocked_audit_node(state):
    run_id = f"RUN-{uuid4().hex[:10].upper()}"
    write_audit({
        "run_id": run_id,
        "blocked": True,
        "blocked_reason": state.get("blocked_reason"),
        "task_type": state.get("task_type"),
    })
    return {"run_id": run_id}
