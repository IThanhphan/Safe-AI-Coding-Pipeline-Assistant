
from datetime import datetime, timezone
from typing import Any

from database.db import init_db

from src.graph.state import PipelineState

from src.guard.input_guard import validate_input
from src.redact.redactor import redact_sensitive_data

from src.prompt.builder import build_prompt
from src.runner.model_runner import run_selected_models

from src.validator.json_validator import validate_model_responses

from src.qa.syntax_checker import check_syntax
from src.qa.security_checker import check_security
from src.qa.quality_checker import check_quality

from src.audit.logger import log_event
from src.audit.reporter import generate_reports


# ============================================================
# COMMON HELPERS
# ============================================================

def _utc_now() -> str:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()


def _build_error_update(
    stage: str,
    exc: Exception,
) -> dict[str, Any]:
    """Build a consistent failed-stage state update."""
    return {
        "status": "failed",
        "current_stage": stage,
        "error_message": f"{stage}: {str(exc)}",
        "completed_at": _utc_now(),
    }


def _log_stage(
    state: PipelineState,
    stage: str,
    status: str,
    message: str,
    metadata: dict[str, Any] | None = None,
) -> list:
    """
    Build an audit event for a node.

    The event is returned as a partial update because
    audit_events uses the operator.add reducer.
    """
    update = log_event(
        state=state,
        stage=stage,
        status=status,
        message=message,
        metadata=metadata,
    )

    return update.get("audit_events", [])


def _is_valid_response(
    response: Any,
) -> bool:
    """Check whether a validated model response is usable."""
    if not isinstance(response, dict):
        return False

    required_fields = {
        "task",
        "summary",
        "code",
        "confidence",
    }

    return required_fields.issubset(response.keys())


# ============================================================
# 1. INITIALIZATION NODE
# ============================================================

def initialize_pipeline(
    state: PipelineState,
) -> dict[str, Any]:
    """
    Initialize pipeline execution.

    Responsibilities:
        - Initialize database tables.
        - Set execution status.
        - Set start timestamp.
        - Initialize basic metadata.

    Does not:
        - Validate user input.
        - Execute models.
        - Make pipeline decisions.
    """
    try:
        init_db()

        started_at = state.get("started_at") or _utc_now()

        update: dict[str, Any] = {
            "status": "running",
            "current_stage": "initialization",
            "started_at": started_at,
            "error_message": None,
        }

        return update

    except Exception as exc:
        return _build_error_update(
            "initialization",
            exc,
        )


# ============================================================
# 2. INPUT GUARD NODE
# ============================================================

def input_guard_node(
    state: PipelineState,
) -> dict[str, Any]:
    """
    Validate user input before processing.

    Calls:
        src.guard.input_guard.validate_input()

    Responsibilities:
        - Validate task.
        - Validate input type and length.
        - Detect invalid or incomplete requests.
        - Block invalid input.
    """
    try:
        result = validate_input(state)

        if result.get("guard_blocked"):
            status = "blocked"
            message = "Input guard blocked the request."
        else:
            status = "completed"
            message = "Input guard validation completed."

        audit_events = _log_stage(
            state=state,
            stage="input_guard",
            status=status,
            message=message,
            metadata={
                "guard_passed": result.get("guard_passed"),
                "issue_count": len(
                    result.get("guard_issues", [])
                ),
            },
        )

        return {
            **result,
            "current_stage": "input_guard",
            "audit_events": audit_events,
        }

    except Exception as exc:
        return _build_error_update(
            "input_guard",
            exc,
        )


# ============================================================
# 3. REDACTION AND SAFETY NODE
# ============================================================


def redaction_node(
    state: PipelineState,
) -> dict[str, Any]:
    """
    Detect and redact sensitive information.

    Responsibilities:
        - Detect sensitive information.
        - Redact sensitive content.
        - Update processed_input and redaction fields.
        - Record redaction audit information.
    """
    try:
        # 1. Execute redaction using the current PipelineState.
        updates = redact_sensitive_data(state)

        # 2. Extract redaction information.
        sensitive_data_detected = updates.get(
            "sensitive_data_detected",
            False,
        )

        sensitive_data_types = updates.get(
            "sensitive_data_types",
            [],
        )

        redaction_performed = updates.get(
            "redaction_performed",
            False,
        )

        # 3. Record audit event.
        audit_events = _log_stage(
            state=state,
            stage="redaction",
            status="completed",
            message="Sensitive data processing completed.",
            metadata={
                "sensitive_data_detected": (
                    sensitive_data_detected
                ),
                "redaction_performed": (
                    redaction_performed
                ),
                "sensitive_data_types": (
                    sensitive_data_types
                ),
                "sensitive_type_count": len(
                    sensitive_data_types
                ),
            },
        )

        # 4. Return PipelineState updates.
        return {
            **updates,
            "current_stage": "redaction",
            "audit_events": audit_events,
        }

    except Exception as exc:
        return _build_error_update(
            "redaction",
            exc,
        )


# ============================================================
# 4. PROMPT BUILDER NODE
# ============================================================

def prompt_builder_node(
    state: PipelineState,
) -> dict[str, Any]:
    """
    Construct the final prompt.

    Calls:
        src.prompt.builder.build_prompt()

    Responsibilities:
        - Load the correct task template.
        - Include processed user input.
        - Include response JSON Schema.
        - Produce final_prompt.
    """
    try:
        prompt_version = state.get(
            "prompt_version",
            "v1",
        )

        updates = build_prompt(
            state=state,
            prompt_version=prompt_version,
        )

        audit_events = _log_stage(
            state=state,
            stage="prompt_builder",
            status="completed",
            message="Prompt construction completed.",
            metadata={
                "prompt_version": updates.get(
                    "prompt_version"
                ),
            },
        )

        return {
            **updates,
            "current_stage": "prompt_builder",
            "audit_events": audit_events,
        }

    except Exception as exc:
        return _build_error_update(
            "prompt_builder",
            exc,
        )


# ============================================================
# 5. MODEL RUNNER NODE
# ============================================================

def model_runner_node(
    state: PipelineState,
) -> dict[str, Any]:
    """
    Execute selected LLM providers.

    Calls:
        src.runner.model_runner.run_selected_models()

    Responsibilities:
        - Execute selected models.
        - Collect raw responses.
        - Collect model execution errors.
        - Record execution time.
    """
    try:
        updates = run_selected_models(state)

        model_results = updates.get(
            "model_results",
            [],
        )

        success_count = sum(
            not bool(result.get("error"))
            for result in model_results
        )

        failure_count = len(model_results) - success_count

        audit_events = _log_stage(
            state=state,
            stage="model_execution",
            status=(
                "completed"
                if success_count > 0
                else "failed"
            ),
            message="Model execution finished.",
            metadata={
                "total_models": len(model_results),
                "success_count": success_count,
                "failure_count": failure_count,
            },
        )

        return {
            **updates,
            "current_stage": "model_execution",
            "audit_events": audit_events,
        }

    except Exception as exc:
        return _build_error_update(
            "model_execution",
            exc,
        )


# ============================================================
# 6. JSON VALIDATION NODE
# ============================================================

def json_validation_node(
    state: PipelineState,
) -> dict[str, Any]:
    """
    Parse and validate model responses.

    Calls:
        src.validator.json_validator.validate_model_responses()

    Responsibilities:
        - Parse raw model JSON.
        - Validate JSON Schema.
        - Validate response task consistency.
        - Collect validation errors.
    """
    try:
        updates = validate_model_responses(state)

        validated_responses = updates.get(
            "validated_responses",
            {},
        )

        validation_passed = updates.get(
            "validation_passed",
            False,
        )

        audit_events = _log_stage(
            state=state,
            stage="json_validation",
            status=(
                "completed"
                if validation_passed
                else "failed"
            ),
            message="Model response validation completed.",
            metadata={
                "valid_response_count": len(
                    validated_responses
                ),
                "validation_passed": validation_passed,
            },
        )

        return {
            **updates,
            "current_stage": "json_validation",
            "audit_events": audit_events,
        }

    except Exception as exc:
        return _build_error_update(
            "json_validation",
            exc,
        )


# ============================================================
# 7. RESPONSE SELECTION NODE
# ============================================================

def select_response_node(
    state: PipelineState,
) -> dict[str, Any]:
    """
    Select a valid response from available model results.

    Selection strategy:
        1. Follow selected_models priority order.
        2. Select the first valid response.
        3. Fall back to the first available valid response.

    This node does not claim that the selected response
    is objectively better than other model responses.
    """
    validated_responses = state.get(
        "validated_responses",
        {},
    )

    selected_models = state.get(
        "selected_models",
        [],
    )

    selected_provider = None
    selected_response = None

    # Follow the user's configured provider order.
    for provider in selected_models:
        response = validated_responses.get(provider)

        if _is_valid_response(response):
            selected_provider = provider
            selected_response = response
            break

    # Defensive fallback if selected_models is unavailable.
    if selected_response is None:
        for provider, response in validated_responses.items():
            if _is_valid_response(response):
                selected_provider = provider
                selected_response = response
                break

    if selected_response is None:
        return {
            "status": "failed",
            "current_stage": "response_selection",
            "error_message": (
                "No valid model response is available."
            ),
            "validation_passed": False,
            "completed_at": _utc_now(),
        }

    generated_code = selected_response.get("code", "")

    comparison_result = {
        "selection_strategy": "configured_provider_priority",
        "selected_provider": selected_provider,
        "available_valid_providers": list(
            validated_responses.keys()
        ),
    }

    audit_events = _log_stage(
        state=state,
        stage="response_selection",
        status="completed",
        message="A valid model response was selected.",
        metadata={
            "selected_model": selected_provider,
        },
    )

    return {
        "selected_model": selected_provider,
        "selected_response": selected_response,
        "generated_code": generated_code,
        "comparison_result": comparison_result,
        "current_stage": "response_selection",
        "audit_events": audit_events,
    }


# ============================================================
# 8. SYNTAX CHECK NODE
# ============================================================

def syntax_check_node(
    state: PipelineState,
) -> dict[str, Any]:
    """Run syntax checker."""
    try:
        updates = check_syntax(state)

        audit_events = _log_stage(
            state=state,
            stage="syntax_check",
            status=(
                "completed"
                if updates.get("qa_result", {}).get(
                    "syntax_passed"
                )
                else "failed"
            ),
            message="Syntax checking completed.",
        )

        return {
            **updates,
            "current_stage": "syntax_check",
            "audit_events": audit_events,
        }

    except Exception as exc:
        return _build_error_update(
            "syntax_check",
            exc,
        )


# ============================================================
# 9. SECURITY CHECK NODE
# ============================================================

def security_check_node(
    state: PipelineState,
) -> dict[str, Any]:
    """Run security checker."""
    try:
        updates = check_security(state)

        audit_events = _log_stage(
            state=state,
            stage="security_check",
            status=(
                "completed"
                if updates.get("qa_result", {}).get(
                    "security_passed"
                )
                else "failed"
            ),
            message="Security checking completed.",
        )

        return {
            **updates,
            "current_stage": "security_check",
            "audit_events": audit_events,
        }

    except Exception as exc:
        return _build_error_update(
            "security_check",
            exc,
        )


# ============================================================
# 10. QUALITY CHECK NODE
# ============================================================

def quality_check_node(
    state: PipelineState,
) -> dict[str, Any]:
    """Run code quality checker."""
    try:
        updates = check_quality(state)

        audit_events = _log_stage(
            state=state,
            stage="quality_check",
            status=(
                "completed"
                if updates.get("qa_result", {}).get(
                    "quality_passed"
                )
                else "failed"
            ),
            message="Code quality checking completed.",
        )

        return {
            **updates,
            "current_stage": "quality_check",
            "audit_events": audit_events,
        }

    except Exception as exc:
        return _build_error_update(
            "quality_check",
            exc,
        )


# ============================================================
# 11. DECISION NODE
# ============================================================

def decision_node(
    state: PipelineState,
) -> dict[str, Any]:
    """
    Determine final pipeline decision.

    Decision rules:
        - Reject: input or safety guard blocked the request.
        - Reject: a critical security issue exists.
        - Fix: QA failed or high-severity issues exist.
        - Accept: QA passed without critical/high issues.

    This is a deterministic rule-based decision.
    """
    qa_result = state.get("qa_result") or {}

    issues = qa_result.get(
        "issues",
        state.get("qa_issues", []),
    )

    qa_passed = (
        qa_result.get("syntax_passed", False)
        and qa_result.get("security_passed", False)
        and qa_result.get("quality_passed", False)
    )

    critical_issues = [
        issue
        for issue in issues
        if issue.get("severity") == "critical"
    ]

    high_issues = [
        issue
        for issue in issues
        if issue.get("severity") == "high"
    ]

    if state.get("guard_blocked") or state.get("safety_blocked"):
        decision = "reject"
        reason = (
            "Request was blocked by input guard or safety checks."
        )

    elif critical_issues:
        decision = "reject"
        reason = (
            "Critical security or quality issues were detected."
        )

    elif not qa_passed or high_issues:
        decision = "fix"
        reason = (
            "The generated code did not pass all QA checks."
        )

    else:
        decision = "accept"
        reason = (
            "The generated code passed all configured QA checks."
        )

    final_response = state.get("selected_response") or {}

    final_summary = final_response.get("summary", "")
    final_code = final_response.get("code", "")

    if decision == "reject":
        final_code = ""

    audit_events = _log_stage(
        state=state,
        stage="decision",
        status="completed",
        message=f"Final decision: {decision}.",
        metadata={
            "decision": decision,
            "qa_passed": qa_passed,
            "critical_issue_count": len(critical_issues),
            "high_issue_count": len(high_issues),
        },
    )

    return {
        "decision": decision,
        "decision_reason": reason,
        "requires_fix": decision == "fix",
        "qa_passed": qa_passed,
        "final_summary": final_summary,
        "final_code": final_code,
        "final_issues": issues,
        "status": "completed",
        "current_stage": "decision",
        "completed_at": _utc_now(),
        "audit_events": audit_events,
    }


# ============================================================
# 12. BLOCKED NODE
# ============================================================

def blocked_node(
    state: PipelineState,
) -> dict[str, Any]:
    """Finalize a request blocked by input or safety checks."""
    if state.get("guard_blocked") or not state.get("guard_passed", True):
        reason = (
            state.get("guard_reason")
            or "Request was blocked by input guard."
        )
    elif state.get("safety_blocked") or not state.get("safety_passed", True):
        reason = (
            state.get("safety_reason")
            or "Request was blocked by redaction/safety check."
        )
    else:
        reason = "Request was blocked by pipeline guard."

    audit_events = _log_stage(
        state=state,
        stage="pipeline",
        status="blocked",
        message=reason,
    )

    return {
        "status": "completed",
        "decision": "reject",
        "decision_reason": reason,
        "requires_fix": False,
        "final_summary": reason,
        "final_code": "",
        "completed_at": _utc_now(),
        "current_stage": "blocked",
        "audit_events": audit_events,
    }


# ============================================================
# 13. FAILURE NODE
# ============================================================

def failure_node(
    state: PipelineState,
) -> dict[str, Any]:
    """Finalize an execution failure."""
    error_message = (
        state.get("error_message")
        or "Pipeline execution failed."
    )

    audit_events = _log_stage(
        state=state,
        stage="pipeline",
        status="failed",
        message=error_message,
    )

    return {
        "status": "failed",
        "decision": "reject",
        "decision_reason": error_message,
        "requires_fix": False,
        "final_summary": error_message,
        "final_code": "",
        "completed_at": _utc_now(),
        "current_stage": "failed",
        "audit_events": audit_events,
    }


# ============================================================
# 14. AUDIT NODE
# ============================================================

def audit_node(
    state: PipelineState,
) -> dict[str, Any]:
    """Record final pipeline execution information."""
    try:
        update = log_event(
            state=state,
            stage="pipeline",
            status=state.get("status", "completed"),
            message=(
                "Pipeline execution reached the audit stage."
            ),
            metadata={
                "task": state.get("task"),
                "decision": state.get("decision"),
                "selected_model": state.get("selected_model"),
                "confidence": state.get("confidence"),
            },
        )

        return {
            "current_stage": "audit",
            "audit_events": update.get("audit_events", []),
        }

    except Exception as exc:
        # Do not hide the existing pipeline decision.
        return {
            "error_message": (
                f"Audit logging failed: {str(exc)}"
            ),
            "current_stage": "audit",
        }


# ============================================================
# 15. REPORT NODE
# ============================================================

def report_node(
    state: PipelineState,
) -> dict[str, Any]:
    """Generate audit and QA reports."""
    try:
        report_info = generate_reports(state)

        return {
            "audit_log_path": report_info["audit_log_path"],
            "report_path": report_info["report_path"],
            "current_stage": "reporting",
        }

    except Exception as exc:
        return {
            "error_message": (
                f"Report generation failed: {str(exc)}"
            ),
            "current_stage": "reporting",
        }
