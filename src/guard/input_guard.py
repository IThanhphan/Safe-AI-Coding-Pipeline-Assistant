
import re
from typing import Any

from src.graph.state import PipelineState, TaskType


# ============================================================
# INPUT GUARD CONFIGURATION
# ============================================================

MIN_INPUT_LENGTH = 10
MAX_INPUT_LENGTH = 20_000

VALID_TASKS = {
    "generate",
    "debug",
    "review",
}

# Các placeholder không được xem là nội dung code thực tế.
PLACEHOLDERS = {
    "your code here",
    "insert code here",
    "paste your code here",
    "todo",
    "n/a",
    "none",
    "...",
    "???",
}


# ============================================================
# VALIDATION HELPERS
# ============================================================

def _validate_input_type(value: Any) -> list[str]:
    """Validate original_input data type."""

    if not isinstance(value, str):
        return ["original_input must be a string."]

    return []


def _validate_input_length(value: str) -> list[str]:
    """Validate input length."""

    issues = []

    if not value.strip():
        issues.append("Input cannot be empty.")

    elif len(value.strip()) < MIN_INPUT_LENGTH:
        issues.append(
            f"Input is too short. Minimum length is {MIN_INPUT_LENGTH} characters."
        )

    if len(value) > MAX_INPUT_LENGTH:
        issues.append(
            f"Input exceeds maximum length of {MAX_INPUT_LENGTH} characters."
        )

    return issues


def _validate_task(task: Any) -> list[str]:
    """Validate task type."""

    if not isinstance(task, str):
        return ["Task must be a string."]

    if task not in VALID_TASKS:
        return [
            "Invalid task. Supported tasks: generate, debug, review."
        ]

    return []


def _contains_placeholder(text: str) -> bool:
    """Check whether the entire input is only a placeholder."""

    normalized = text.strip().lower()

    return normalized in PLACEHOLDERS


# ============================================================
# TASK-SPECIFIC VALIDATION
# ============================================================

def _validate_generate_input(text: str) -> list[str]:
    """Validate code generation request."""

    issues = []

    if len(text.split()) < 3:
        issues.append(
            "Generate task must contain a meaningful description of the code requirement."
        )

    if _contains_placeholder(text):
        issues.append(
            "Generate task cannot contain placeholder-only content."
        )

    return issues


def _validate_debug_input(text: str) -> list[str]:
    """Validate debugging request."""

    issues = []

    code_indicators = [
        r"\bdef\s+\w+\s*\(",
        r"\bclass\s+\w+",
        r"\bfunction\s+\w+",
        r"\bpublic\s+(?:static\s+)?\w+",
        r"\bimport\s+[\w.]+",
        r"\bconst\s+\w+",
        r"\blet\s+\w+",
        r"\bvar\s+\w+",
        r"[{};]",
    ]

    has_code = any(
        re.search(pattern, text)
        for pattern in code_indicators
    )

    if not has_code:
        issues.append(
            "Debug task must include code or a recognizable code snippet."
        )

    error_indicators = [
        "error",
        "exception",
        "bug",
        "issue",
        "failed",
        "failure",
        "not working",
        "unexpected",
        "traceback",
        "lỗi",
        "sai",
        "không hoạt động",
        "ngoại lệ",
    ]

    has_error_description = any(
        indicator in text.lower()
        for indicator in error_indicators
    )

    if not has_error_description:
        issues.append(
            "Debug task must describe the error, bug, or unexpected behavior."
        )

    return issues


def _validate_review_input(text: str) -> list[str]:
    """Validate code review request."""

    issues = []

    code_indicators = [
        r"\bdef\s+\w+\s*\(",
        r"\bclass\s+\w+",
        r"\bfunction\s+\w+",
        r"\bpublic\s+(?:static\s+)?\w+",
        r"\bimport\s+[\w.]+",
        r"\bconst\s+\w+",
        r"\blet\s+\w+",
        r"\bvar\s+\w+",
        r"[{};]",
    ]

    has_code = any(
        re.search(pattern, text)
        for pattern in code_indicators
    )

    if not has_code:
        issues.append(
            "Review task must include code or a recognizable code snippet."
        )

    if _contains_placeholder(text):
        issues.append(
            "Review task cannot contain placeholder-only content."
        )

    return issues


# ============================================================
# MAIN VALIDATION FUNCTION
# ============================================================

def validate_input(state: PipelineState) -> dict[str, Any]:
    """
    Validate the original user input before pipeline execution.

    This function performs:
        1. Input type validation.
        2. Input length validation.
        3. Task validation.
        4. Task-specific structural validation.

    Returns partial updates for PipelineState.

    This module does not perform:
        - Sensitive data redaction.
        - Dangerous content detection.
        - Prompt construction.
        - LangGraph node orchestration.
    """

    issues: list[str] = []

    original_input = state.get("original_input")
    task = state.get("task")

    # --------------------------------------------------------
    # 1. Validate input type
    # --------------------------------------------------------

    issues.extend(
        _validate_input_type(original_input)
    )

    # --------------------------------------------------------
    # 2. Validate task
    # --------------------------------------------------------

    issues.extend(
        _validate_task(task)
    )

    # --------------------------------------------------------
    # 3. Validate input content
    # --------------------------------------------------------

    if isinstance(original_input, str):

        issues.extend(
            _validate_input_length(original_input)
        )

        # Avoid task-specific checks when basic input is invalid.
        if (
            original_input.strip()
            and MIN_INPUT_LENGTH <= len(original_input.strip()) <= MAX_INPUT_LENGTH
            and task in VALID_TASKS
        ):

            if task == "generate":
                issues.extend(
                    _validate_generate_input(original_input)
                )

            elif task == "debug":
                issues.extend(
                    _validate_debug_input(original_input)
                )

            elif task == "review":
                issues.extend(
                    _validate_review_input(original_input)
                )

    # --------------------------------------------------------
    # 4. Build validation result
    # --------------------------------------------------------

    passed = len(issues) == 0

    return {
        "guard_passed": passed,
        "guard_blocked": not passed,
        "guard_reason": (
            "Input validation passed."
            if passed
            else "Input validation failed."
        ),
        "guard_issues": issues,
    }
