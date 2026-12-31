
import ast
import re
from typing import Any

from src.graph.state import PipelineState


# Potentially dangerous Python function calls.
DANGEROUS_CALLS = {
    "eval": {
        "severity": "critical",
        "description": "Potential use of eval() to execute dynamic code.",
        "suggestion": (
            "Avoid eval(). Use safer alternatives such as "
            "ast.literal_eval() when appropriate."
        ),
    },
    "exec": {
        "severity": "critical",
        "description": "Potential use of exec() to execute dynamic code.",
        "suggestion": (
            "Avoid executing dynamically constructed code. "
            "Use explicit functions and controlled logic."
        ),
    },
}

# Regular expressions for common security risks.
SECURITY_PATTERNS = [
    {
        "name": "hardcoded_secret",
        "pattern": re.compile(
            r"""(?i)\b(?:api[_-]?key|secret[_-]?key|password|passwd|access[_-]?token)\b"""
            r"""\s*[:=]\s*["'][^"'\s]{8,}["']"""
        ),
        "severity": "high",
        "category": "security",
        "description": "Possible hardcoded credential or secret.",
        "suggestion": (
            "Move sensitive values to environment variables "
            "or a secure secret manager."
        ),
    },
    {
        "name": "disabled_tls_verification",
        "pattern": re.compile(
            r"""(?i)\bverify\s*=\s*False\b"""
        ),
        "severity": "high",
        "category": "security",
        "description": (
            "TLS certificate verification appears to be disabled."
        ),
        "suggestion": (
            "Enable TLS certificate verification when making "
            "HTTPS requests."
        ),
    },
    {
        "name": "sql_string_concatenation",
        "pattern": re.compile(
            r"""(?i)\b(?:execute|executemany)\s*\("""
            r"""[^)]*(?:f["']|["'][^)]*\+|\.format\s*\()"""
        ),
        "severity": "high",
        "category": "security",
        "description": (
            "Possible SQL query construction using string "
            "interpolation or concatenation."
        ),
        "suggestion": (
            "Use parameterized queries instead of directly "
            "interpolating user input into SQL statements."
        ),
    },
]


def _validate_code(code: Any) -> list[str]:
    """Validate generated code input."""
    if not isinstance(code, str):
        return ["Generated code must be a string."]

    if not code.strip():
        return ["Generated code must not be empty."]

    return []


def _get_call_name(node: ast.Call) -> str | None:
    """Extract function name from an AST Call node."""
    if isinstance(node.func, ast.Name):
        return node.func.id

    if isinstance(node.func, ast.Attribute):
        return node.func.attr

    return None


def _check_dangerous_calls(code: str) -> list[dict[str, str]]:
    """Detect potentially dangerous Python function calls."""
    issues: list[dict[str, str]] = []

    try:
        tree = ast.parse(code)
    except SyntaxError:
        # Syntax checker is responsible for reporting syntax errors.
        return issues

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        function_name = _get_call_name(node)

        if function_name in DANGEROUS_CALLS:
            config = DANGEROUS_CALLS[function_name]

            issues.append(
                {
                    "severity": config["severity"],
                    "category": "security",
                    "description": (
                        f"{config['description']} "
                        f"Line: {node.lineno}."
                    ),
                    "suggestion": config["suggestion"],
                }
            )

        # Detect pickle.loads().
        if (
            isinstance(node.func, ast.Attribute)
            and node.func.attr == "loads"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "pickle"
        ):
            issues.append(
                {
                    "severity": "critical",
                    "category": "security",
                    "description": (
                        "Potential unsafe deserialization "
                        f"using pickle.loads(). Line: {node.lineno}."
                    ),
                    "suggestion": (
                        "Avoid deserializing untrusted data "
                        "with pickle. Consider safer data formats."
                    ),
                }
            )

        # Detect subprocess calls using shell=True.
        if (
            isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "subprocess"
        ):
            shell_enabled = any(
                keyword.arg == "shell"
                and isinstance(keyword.value, ast.Constant)
                and keyword.value.value is True
                for keyword in node.keywords
            )

            if shell_enabled:
                issues.append(
                    {
                        "severity": "critical",
                        "category": "security",
                        "description": (
                            "subprocess call uses shell=True. "
                            f"Line: {node.lineno}."
                        ),
                        "suggestion": (
                            "Avoid shell=True when processing "
                            "untrusted input. Pass command arguments "
                            "as a list instead."
                        ),
                    }
                )

    return issues


def _check_security_patterns(code: str) -> list[dict[str, str]]:
    """Detect common security patterns using regular expressions."""
    issues: list[dict[str, str]] = []

    for config in SECURITY_PATTERNS:
        matches = config["pattern"].finditer(code)

        for match in matches:
            line_number = code.count(
                "\n", 0, match.start()
            ) + 1

            issues.append(
                {
                    "severity": config["severity"],
                    "category": config["category"],
                    "description": (
                        f"{config['description']} "
                        f"Line: {line_number}."
                    ),
                    "suggestion": config["suggestion"],
                }
            )

    return issues


def _deduplicate_issues(
    issues: list[dict[str, str]],
) -> list[dict[str, str]]:
    """Remove duplicate security findings."""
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


def check_security(state: PipelineState) -> dict[str, Any]:
    """
    Check generated code for common security risks.

    Responsibilities:
        - Detect potentially dangerous function calls.
        - Detect common insecure coding patterns.
        - Identify possible hardcoded credentials.
        - Return structured security findings.

    Does not:
        - Execute generated code.
        - Guarantee that code is vulnerability-free.
        - Perform penetration testing.
        - Automatically fix vulnerabilities.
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
                    "category": "security",
                    "description": description,
                    "suggestion": (
                        "Provide valid generated code before "
                        "running security checks."
                    ),
                }
            )
    else:
        issues.extend(_check_dangerous_calls(code))
        issues.extend(_check_security_patterns(code))

    issues = _deduplicate_issues(issues)

    security_passed = not any(
        issue["severity"] in {"critical", "high"}
        for issue in issues
    )

    details = {
        "checker": "security_checker",
        "status": (
            "passed" if security_passed else "failed"
        ),
        "issue_count": len(issues),
        "critical_count": sum(
            issue["severity"] == "critical"
            for issue in issues
        ),
        "high_count": sum(
            issue["severity"] == "high"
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
        "security_passed": security_passed,
        "passed": (
            previous_result.get("syntax_passed", True)
            and security_passed
            and previous_result.get("quality_passed", True)
        ),
        "issues": merged_issues,
        "details": {
            **previous_result.get("details", {}),
            "security": details,
        },
    }

    return {
        "qa_result": updated_result,
        "qa_issues": merged_qa_issues,
    }
