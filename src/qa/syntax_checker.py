
import ast
from typing import Any

from src.graph.state import PipelineState


SUPPORTED_LANGUAGES = {"python", "py"}


def _normalize_language(language: str | None) -> str:
    """Normalize programming language name."""
    if not isinstance(language, str):
        return ""

    return language.strip().lower()


def _validate_code_type(code: Any) -> list[str]:
    """Validate generated code type."""
    if not isinstance(code, str):
        return ["Generated code must be a string."]

    if not code.strip():
        return ["Generated code must not be empty."]

    return []


def _check_python_syntax(code: str) -> list[str]:
    """Check Python syntax using AST parser."""
    try:
        ast.parse(code)
    except SyntaxError as exc:
        location = (
            f"line {exc.lineno}, column {exc.offset}"
            if exc.lineno is not None
            else "unknown location"
        )

        return [
            f"Python syntax error at {location}: {exc.msg}"
        ]

    return []


def check_syntax(state: PipelineState) -> dict[str, Any]:
    """
    Check syntax of generated code.

    Responsibilities:
        - Validate generated code type.
        - Check empty code.
        - Parse Python code to detect syntax errors.
        - Report unsupported language checks.

    Does not:
        - Execute generated code.
        - Fix syntax errors.
        - Check security vulnerabilities.
        - Evaluate code quality.
        - Make the final pipeline decision.
    """
    code = state.get("generated_code", "")
    language = _normalize_language(
        state.get("programming_language")
    )

    issues: list[dict[str, str]] = []
    details: dict[str, Any] = {
        "language": language or "unknown",
        "checker": "syntax_checker",
    }

    code_errors = _validate_code_type(code)

    if code_errors:
        syntax_passed = False

        for description in code_errors:
            issues.append(
                {
                    "severity": "high",
                    "category": "bug",
                    "description": description,
                    "suggestion": (
                        "Provide non-empty generated code "
                        "before running syntax checks."
                    ),
                }
            )

        details["status"] = "failed"

    elif language in SUPPORTED_LANGUAGES:
        syntax_errors = _check_python_syntax(code)

        syntax_passed = not syntax_errors

        for description in syntax_errors:
            issues.append(
                {
                    "severity": "high",
                    "category": "bug",
                    "description": description,
                    "suggestion": (
                        "Fix the reported Python syntax error "
                        "and validate the code again."
                    ),
                }
            )

        details["status"] = (
            "passed" if syntax_passed else "failed"
        )

    else:
        # Do not claim that unsupported languages were parsed.
        syntax_passed = True

        details["status"] = "skipped"
        details["reason"] = (
            f"Syntax validation for '{language or 'unknown'}' "
            "is not supported by the current checker."
        )

    details["issue_count"] = len(issues)

    previous_result = state.get("qa_result") or {}
    previous_issues = previous_result.get("issues", [])

    previous_qa_issues = state.get("qa_issues", [])

    merged_issues = previous_issues + issues
    merged_qa_issues = previous_qa_issues + issues

    updated_result = {
        **previous_result,
        "syntax_passed": syntax_passed,
        "passed": (
            syntax_passed
            and previous_result.get("security_passed", True)
            and previous_result.get("quality_passed", True)
        ),
        "issues": merged_issues,
        "details": {
            **previous_result.get("details", {}),
            "syntax": details,
        },
    }

    return {
        "qa_result": updated_result,
        "qa_issues": merged_qa_issues,
    }
