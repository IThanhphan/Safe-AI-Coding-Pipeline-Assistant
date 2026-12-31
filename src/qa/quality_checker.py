
import re
from typing import Any


from src.graph.state import PipelineState


MAX_CODE_LENGTH = 20_000
MAX_LINE_LENGTH = 120
MAX_CONSECUTIVE_BLANK_LINES = 2

PLACEHOLDER_PATTERNS = [
    re.compile(r"(?i)\bTODO\b"),
    re.compile(r"(?i)\bFIXME\b"),
    re.compile(r"(?i)\bIMPLEMENT\s+HERE\b"),
    re.compile(r"(?i)\bYOUR\s+CODE\s+HERE\b"),
    re.compile(r"(?i)\bNOT\s+IMPLEMENTED\b"),
]


def _validate_code(code: Any) -> list[str]:
    """Validate generated code input."""
    if not isinstance(code, str):
        return ["Generated code must be a string."]

    if not code.strip():
        return ["Generated code must not be empty."]

    return []


def _check_code_length(code: str) -> list[dict[str, str]]:
    """Check generated code length."""
    issues: list[dict[str, str]] = []

    if len(code) > MAX_CODE_LENGTH:
        issues.append(
            {
                "severity": "medium",
                "category": "maintainability",
                "description": (
                    f"Generated code exceeds the maximum "
                    f"length of {MAX_CODE_LENGTH} characters."
                ),
                "suggestion": (
                    "Reduce unnecessary code and split large "
                    "components into smaller modules when appropriate."
                ),
            }
        )

    return issues


def _check_placeholder_patterns(
    code: str,
) -> list[dict[str, str]]:
    """Detect unfinished implementation placeholders."""
    issues: list[dict[str, str]] = []

    for pattern in PLACEHOLDER_PATTERNS:
        for match in pattern.finditer(code):
            line_number = code.count(
                "\n", 0, match.start()
            ) + 1

            issues.append(
                {
                    "severity": "medium",
                    "category": "maintainability",
                    "description": (
                        f"Potential unfinished placeholder "
                        f"'{match.group()}' at line {line_number}."
                    ),
                    "suggestion": (
                        "Complete the implementation or remove "
                        "the placeholder before submitting the code."
                    ),
                }
            )

    return issues


def _check_line_length(code: str) -> list[dict[str, str]]:
    """Detect excessively long code lines."""
    issues: list[dict[str, str]] = []

    for line_number, line in enumerate(
        code.splitlines(),
        start=1,
    ):
        if len(line) > MAX_LINE_LENGTH:
            issues.append(
                {
                    "severity": "low",
                    "category": "readability",
                    "description": (
                        f"Line {line_number} contains "
                        f"{len(line)} characters, exceeding "
                        f"the recommended limit of "
                        f"{MAX_LINE_LENGTH}."
                    ),
                    "suggestion": (
                        "Break long expressions into smaller "
                        "lines to improve readability."
                    ),
                }
            )

    return issues


def _check_blank_lines(code: str) -> list[dict[str, str]]:
    """Detect excessive consecutive blank lines."""
    issues: list[dict[str, str]] = []

    blank_line_count = 0

    for line_number, line in enumerate(
        code.splitlines(),
        start=1,
    ):
        if not line.strip():
            blank_line_count += 1

            if blank_line_count == MAX_CONSECUTIVE_BLANK_LINES + 1:
                issues.append(
                    {
                        "severity": "low",
                        "category": "readability",
                        "description": (
                            "Too many consecutive blank lines "
                            f"near line {line_number}."
                        ),
                        "suggestion": (
                            "Remove unnecessary blank lines "
                            "to improve code readability."
                        ),
                    }
                )
        else:
            blank_line_count = 0

    return issues


def _check_duplicate_lines(code: str) -> list[dict[str, str]]:
    """Detect consecutive duplicate non-empty lines."""
    issues: list[dict[str, str]] = []

    previous_line = None

    for line_number, line in enumerate(
        code.splitlines(),
        start=1,
    ):
        normalized_line = line.strip()

        if not normalized_line:
            previous_line = None
            continue

        if normalized_line == previous_line:
            issues.append(
                {
                    "severity": "low",
                    "category": "maintainability",
                    "description": (
                        "Duplicate consecutive code line "
                        f"detected at line {line_number}."
                    ),
                    "suggestion": (
                        "Review repeated statements and remove "
                        "unnecessary duplication."
                    ),
                }
            )

        previous_line = normalized_line

    return issues


def _deduplicate_issues(
    issues: list[dict[str, str]],
) -> list[dict[str, str]]:
    """Remove duplicate quality findings."""
    unique_issues: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    for issue in issues:
        key = (
            issue["description"],
            issue["suggestion"],
        )

        if key not in seen:
            seen.add(key)
            unique_issues.append(issue)

    return unique_issues


def check_quality(state: PipelineState) -> dict[str, Any]:
    """
    Check basic generated code quality.

    Responsibilities:
        - Check code length.
        - Detect unfinished placeholders.
        - Check line length.
        - Detect excessive blank lines.
        - Detect consecutive duplicate lines.
        - Return structured quality findings.

    Does not:
        - Execute generated code.
        - Perform syntax validation.
        - Perform security analysis.
        - Automatically refactor code.
        - Make the final pipeline decision.
    """
    code = state.get("generated_code", "")

    code_errors = _validate_code(code)

    issues: list[dict[str, str]] = []

    if code_errors:
        for description in code_errors:
            issues.append(
                {
                    "severity": "high",
                    "category": "maintainability",
                    "description": description,
                    "suggestion": (
                        "Provide non-empty generated code "
                        "before running quality checks."
                    ),
                }
            )
    else:
        issues.extend(_check_code_length(code))
        issues.extend(_check_placeholder_patterns(code))
        issues.extend(_check_line_length(code))
        issues.extend(_check_blank_lines(code))
        issues.extend(_check_duplicate_lines(code))

    issues = _deduplicate_issues(issues)

    # Low-severity style findings do not automatically fail QA.
    quality_passed = not any(
        issue["severity"] in {"critical", "high"}
        for issue in issues
    )

    details = {
        "checker": "quality_checker",
        "status": (
            "passed" if quality_passed else "failed"
        ),
        "issue_count": len(issues),
        "placeholder_count": sum(
            "placeholder" in issue["description"].lower()
            for issue in issues
        ),
        "readability_issue_count": sum(
            issue["category"] == "readability"
            for issue in issues
        ),
    }

    previous_result = state.get("qa_result") or {}
    previous_issues = previous_result.get("issues", [])
    previous_qa_issues = state.get("qa_issues", [])

    merged_issues = previous_issues + issues
    merged_qa_issues = previous_qa_issues + issues

    updated_result = {
        **previous_result,
        "quality_passed": quality_passed,
        "passed": (
            previous_result.get("syntax_passed", True)
            and previous_result.get("security_passed", True)
            and quality_passed
        ),
        "issues": merged_issues,
        "details": {
            **previous_result.get("details", {}),
            "quality": details,
        },
    }

    return {
        "qa_result": updated_result,
        "qa_issues": merged_qa_issues,
    }
