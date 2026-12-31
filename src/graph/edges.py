
from src.graph.state import PipelineState


# ============================================================
# COMMON ROUTING HELPERS
# ============================================================

def _is_failed(state: PipelineState) -> bool:
    """Check whether the current pipeline stage failed."""
    return state.get("status") == "failed"


# ============================================================
# 1. INITIALIZATION ROUTING
# ============================================================

def route_after_initialization(
    state: PipelineState,
) -> str:
    """
    Route after database and pipeline initialization.

    Returns:
        failure: Initialization failed.
        input_guard: Initialization succeeded.
    """
    if _is_failed(state):
        return "failure"

    return "input_guard"


# ============================================================
# 2. INPUT GUARD ROUTING
# ============================================================

def route_after_input_guard(
    state: PipelineState,
) -> str:
    """
    Route based on input guard result.

    Returns:
        failure: Input guard execution failed.
        blocked: User input was blocked.
        redaction: Input passed validation.
    """
    if _is_failed(state):
        return "failure"

    if state.get("guard_blocked", False):
        return "blocked"

    if not state.get("guard_passed", False):
        return "blocked"

    return "redaction"


# ============================================================
# 3. REDACTION ROUTING
# ============================================================

def route_after_redaction(
    state: PipelineState,
) -> str:
    """
    Route based on sensitive-data and safety checks.

    Returns:
        failure: Redaction execution failed.
        blocked: Safety check blocked the request.
        prompt_builder: Request passed safety checks.
    """
    if _is_failed(state):
        return "failure"

    if state.get("safety_blocked", False):
        return "blocked"

    if not state.get("safety_passed", False):
        return "blocked"

    return "prompt_builder"


# ============================================================
# 4. PROMPT BUILDER ROUTING
# ============================================================

def route_after_prompt_builder(
    state: PipelineState,
) -> str:
    """
    Route after prompt construction.

    Returns:
        failure: Prompt construction failed.
        model_runner: Prompt was constructed successfully.
    """
    if _is_failed(state):
        return "failure"

    final_prompt = state.get("final_prompt")

    if not isinstance(final_prompt, str) or not final_prompt.strip():
        return "failure"

    return "model_runner"


# ============================================================
# 5. MODEL RUNNER ROUTING
# ============================================================

def route_after_model_runner(
    state: PipelineState,
) -> str:
    """
    Route after model execution.

    Model execution errors are stored in ModelResult.
    The pipeline proceeds to validation so that successful
    model responses can still be used.

    Returns:
        failure: Model runner itself failed.
        json_validation: Model execution stage completed.
    """
    if _is_failed(state):
        return "failure"

    model_results = state.get("model_results", [])

    if not model_results:
        return "failure"

    return "json_validation"


# ============================================================
# 6. JSON VALIDATION ROUTING
# ============================================================

def route_after_json_validation(
    state: PipelineState,
) -> str:
    """
    Route based on JSON validation result.

    Returns:
        failure: Validation execution failed or no valid response.
        response_selection: At least one valid response exists.
    """
    if _is_failed(state):
        return "failure"

    if not state.get("validation_passed", False):
        return "failure"

    if not state.get("validated_responses"):
        return "failure"

    return "response_selection"


# ============================================================
# 7. RESPONSE SELECTION ROUTING
# ============================================================

def route_after_response_selection(
    state: PipelineState,
) -> str:
    """
    Route after selecting a model response.

    Returns:
        failure: No valid response was selected.
        syntax_check: A valid response was selected.
    """
    if _is_failed(state):
        return "failure"

    if not state.get("selected_response"):
        return "failure"

    return "syntax_check"


# ============================================================
# 8. QA ROUTING
# ============================================================

def route_after_qa(
    state: PipelineState,
) -> str:
    """
    Route after the QA checking sequence.

    Returns:
        failure: A QA checker encountered an execution error.
        decision: All QA checker nodes completed.
    """
    if _is_failed(state):
        return "failure"

    return "decision"


# ============================================================
# 9. FINAL ROUTING
# ============================================================

def route_after_decision(
    state: PipelineState,
) -> str:
    """
    Route after the final decision.

    All final decisions are recorded and reported.
    """
    if _is_failed(state):
        return "failure"

    return "audit"
