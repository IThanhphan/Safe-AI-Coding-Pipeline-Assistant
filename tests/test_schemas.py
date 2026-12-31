
from pydantic import ValidationError

from src.validator.schemas import (
    AIResponseModel,
    IssueModel,
    ValidationResult,
)


def test_valid_response():
    response = AIResponseModel(
        task="generate",
        summary="Generated a simple Python factorial function.",
        code="def factorial(n):\n    return 1 if n <= 1 else n * factorial(n - 1)",
        issues=[],
        confidence="high",
    )

    assert response.task == "generate"
    assert response.confidence == "high"

    print("[PASS] Valid response")


def test_invalid_task():
    try:
        AIResponseModel(
            task="deployment",
            summary="Generated a Python function successfully.",
            code="def hello():\n    return 'Hello World'",
            issues=[],
            confidence="high",
        )
    except ValidationError:
        print("[PASS] Invalid task detected")


def test_invalid_severity():
    try:
        IssueModel(
            severity="urgent",
            category="security",
            description="User input is not validated.",
            suggestion="Validate user input before processing.",
        )
    except ValidationError:
        print("[PASS] Invalid severity detected")


def test_validation_result():
    result = ValidationResult(
        is_valid=False,
        error_type="enum",
        errors=["Invalid task value."],
    )

    assert result.is_valid is False
    assert result.error_type == "enum"

    print("[PASS] ValidationResult")


if __name__ == "__main__":
    test_valid_response()
    test_invalid_task()
    test_invalid_severity()
    test_validation_result()
