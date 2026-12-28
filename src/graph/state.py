
from typing import TypedDict, Any

class PipelineState(TypedDict, total=False):
    request_text: str
    task_type: str
    language: str
    mock_mode: bool
    sanitized_input: str
    redaction_events: list[dict]
    prompt: str
    prompt_version: str
    model_results: list[dict[str, Any]]
    validation_results: list[dict]
    qa_results: list[dict]
    errors: list[str]
    blocked: bool
    blocked_reason: str
    run_id: str
