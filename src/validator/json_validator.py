
import json
from typing import Any

from src.graph.state import (
    ModelResult,
    PipelineState,
)

from src.validator.schemas import (
    validate_response_schema,
)


# ============================================================
# JSON VALIDATOR CONFIGURATION
# ============================================================

VALID_TASKS = {
    "generate",
    "debug",
    "review",
}

SUPPORTED_PROVIDERS = {
    "gemini",
    "groq",
}


# ============================================================
# MODEL RESULT HELPERS
# ============================================================

def _get_provider_name(
    model_result: ModelResult,
    index: int,
) -> str:
    """
    Get the provider name from a model result.

    Args:
        model_result: Result returned by an LLM provider.
        index: Model result position.

    Returns:
        Provider name used as the result dictionary key.
    """

    provider = model_result.get("provider")

    if isinstance(provider, str) and provider in SUPPORTED_PROVIDERS:
        return provider

    return f"unknown_{index}"


def _get_raw_response(
    model_result: ModelResult,
) -> str:
    """
    Extract the raw response returned by an LLM.

    Args:
        model_result: Result returned by an LLM provider.

    Returns:
        Raw response string.

    Raises:
        ValueError: If raw_response is missing or invalid.
    """

    raw_response = model_result.get("raw_response")

    if not isinstance(raw_response, str):
        raise ValueError(
            "Model response must be a string."
        )

    if not raw_response.strip():
        raise ValueError(
            "Model response cannot be empty."
        )

    return raw_response


# ============================================================
# JSON PARSING
# ============================================================

def _parse_json_response(
    raw_response: str,
) -> dict[str, Any]:
    """
    Parse the raw LLM response into a JSON object.

    The model must return raw JSON without Markdown fences
    or additional explanatory text.

    Args:
        raw_response: Raw response returned by the model.

    Returns:
        Parsed JSON dictionary.

    Raises:
        ValueError: If the response is not valid JSON
            or is not a JSON object.
    """

    try:
        parsed_response = json.loads(raw_response)

    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON response: {exc.msg} "
            f"at line {exc.lineno}, column {exc.colno}."
        ) from exc

    if not isinstance(parsed_response, dict):
        raise ValueError(
            "Model response must be a JSON object."
        )

    return parsed_response


# ============================================================
# TASK CONSISTENCY VALIDATION
# ============================================================

def _validate_response_task(
    response: dict[str, Any],
    expected_task: Any,
) -> list[str]:
    """
    Ensure the model response matches the requested task.

    JSON Schema validates whether the response task belongs
    to the supported task enum.

    This helper additionally checks whether the model returned
    the same task requested by the user.

    Args:
        response: Parsed model response.
        expected_task: Task stored in PipelineState.

    Returns:
        List of task consistency errors.
    """

    if not isinstance(expected_task, str):
        return [
            "Requested task is missing or invalid in PipelineState."
        ]

    if expected_task not in VALID_TASKS:
        return [
            "Requested task is not supported."
        ]

    response_task = response.get("task")

    if response_task != expected_task:
        return [
            f"Response task mismatch: expected '{expected_task}', "
            f"received '{response_task}'."
        ]

    return []


# ============================================================
# SINGLE MODEL RESPONSE VALIDATION
# ============================================================

def _validate_model_result(
    model_result: ModelResult,
    expected_task: Any,
) -> tuple[str | None, dict[str, Any] | None, list[str]]:
    """
    Validate a single model result.

    Processing steps:
        1. Check model execution errors.
        2. Extract raw response.
        3. Parse JSON.
        4. Validate JSON Schema.
        5. Validate task consistency.

    Args:
        model_result: Result returned by an LLM provider.
        expected_task: Requested task from PipelineState.

    Returns:
        Tuple containing:
            - Raw response or None.
            - Validated response or None.
            - List of validation errors.
    """

    # --------------------------------------------------------
    # 1. Check model execution error
    # --------------------------------------------------------

    execution_error = model_result.get("error")

    if execution_error:
        return (
            None,
            None,
            [
                f"Model execution failed: {execution_error}"
            ],
        )

    # --------------------------------------------------------
    # 2. Extract raw response
    # --------------------------------------------------------

    try:
        raw_response = _get_raw_response(model_result)

    except ValueError as exc:
        return (
            None,
            None,
            [str(exc)],
        )

    # --------------------------------------------------------
    # 3. Parse JSON response
    # --------------------------------------------------------

    try:
        parsed_response = _parse_json_response(
            raw_response
        )

    except ValueError as exc:
        return (
            raw_response,
            None,
            [str(exc)],
        )

    # --------------------------------------------------------
    # 4. Validate JSON Schema
    # --------------------------------------------------------

    validation_errors = validate_response_schema(
        parsed_response
    )

    if validation_errors:
        return (
            raw_response,
            None,
            validation_errors,
        )

    # --------------------------------------------------------
    # 5. Validate task consistency
    # --------------------------------------------------------

    task_errors = _validate_response_task(
        response=parsed_response,
        expected_task=expected_task,
    )

    if task_errors:
        return (
            raw_response,
            None,
            task_errors,
        )

    return (
        raw_response,
        parsed_response,
        [],
    )


# ============================================================
# MAIN JSON VALIDATION FUNCTION
# ============================================================

def validate_model_responses(
    state: PipelineState,
) -> dict[str, Any]:
    """
    Validate JSON responses returned by selected LLM providers.

    This function performs:
        1. Read model results from PipelineState.
        2. Extract raw model responses.
        3. Parse JSON responses.
        4. Validate responses against JSON Schema.
        5. Check task consistency.
        6. Collect validation results for each provider.
        7. Return partial PipelineState updates.

    Returns partial updates for:
        - raw_model_outputs
        - validated_responses
        - validation_passed
        - validation_errors

    This module does not perform:
        - LLM execution.
        - Prompt construction.
        - Model comparison.
        - Code syntax checking.
        - Security analysis.
        - QA/QC.
        - Final Accept/Fix/Reject decisions.

    Args:
        state: Current pipeline state.

    Returns:
        Partial PipelineState containing validation results.

    Raises:
        ValueError: If model_results is missing or invalid.
    """

    # --------------------------------------------------------
    # 1. Read model results
    # --------------------------------------------------------

    model_results = state.get("model_results")

    if not isinstance(model_results, list) or not model_results:
        raise ValueError(
            "Model results are missing or empty."
        )

    # --------------------------------------------------------
    # 2. Read expected task
    # --------------------------------------------------------

    expected_task = state.get("task")

    # --------------------------------------------------------
    # 3. Initialize validation containers
    # --------------------------------------------------------

    raw_model_outputs: dict[str, str] = {}

    validated_responses: dict[str, dict[str, Any]] = {}

    validation_passed: dict[str, bool] = {}

    validation_errors: dict[str, list[str]] = {}

    # --------------------------------------------------------
    # 4. Validate each model response
    # --------------------------------------------------------

    for index, model_result in enumerate(model_results):

        if not isinstance(model_result, dict):
            raise ValueError(
                f"Invalid model result at index {index}."
            )

        provider = _get_provider_name(
            model_result=model_result,
            index=index,
        )

        (
            raw_response,
            parsed_response,
            errors,
        ) = _validate_model_result(
            model_result=model_result,
            expected_task=expected_task,
        )

        # ----------------------------------------------------
        # 5. Store raw response
        # ----------------------------------------------------

        if raw_response is not None:
            raw_model_outputs[provider] = raw_response

        # ----------------------------------------------------
        # 6. Store validation result
        # ----------------------------------------------------

        passed = len(errors) == 0

        validation_passed[provider] = passed

        validation_errors[provider] = errors

        if passed and parsed_response is not None:
            validated_responses[provider] = parsed_response

    # --------------------------------------------------------
    # 7. Return partial PipelineState update
    # --------------------------------------------------------

    return {
        "raw_model_outputs": raw_model_outputs,
        "validated_responses": validated_responses,
        "validation_passed": validation_passed,
        "validation_errors": validation_errors,
    }
