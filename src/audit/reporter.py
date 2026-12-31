
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.graph.state import PipelineState


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REPORTS_DIR = PROJECT_ROOT / "reports"


def _safe_directory_name(value: str) -> str:
    """Convert request ID into a safe directory name."""
    safe_name = re.sub(
        r"[^a-zA-Z0-9_.-]",
        "_",
        value,
    )

    return safe_name or "unknown_run"


def create_run_report_dir(
    request_id: str,
    base_dir: Path | None = None,
) -> Path:
    """
    Create a dedicated report directory for one pipeline run.
    """
    if not request_id or not request_id.strip():
        raise ValueError("request_id must not be empty.")

    reports_dir = base_dir or DEFAULT_REPORTS_DIR

    run_dir = reports_dir / _safe_directory_name(request_id)

    run_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    return run_dir


def _write_json(
    file_path: Path,
    data: dict[str, Any] | list[Any],
) -> None:
    """Write JSON data using UTF-8 encoding."""
    with file_path.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=4,
            default=str,
        )


def _write_markdown(
    file_path: Path,
    content: str,
) -> None:
    """Write Markdown report using UTF-8 encoding."""
    file_path.write_text(
        content,
        encoding="utf-8",
    )


def _format_value(value: Any, default: str = "N/A") -> str:
    """Format values for Markdown reports."""
    if value is None or value == "":
        return default

    return str(value).replace("|", "\\|").replace("\n", " ")


def _build_audit_report(
    state: PipelineState,
) -> list[dict[str, Any]]:
    """Convert audit events into JSON-serializable records."""
    events = state.get("audit_events", [])

    return [
        {
            "timestamp": event.get("timestamp"),
            "stage": event.get("stage"),
            "status": event.get("status"),
            "message": event.get("message"),
            "metadata": event.get("metadata", {}),
        }
        for event in events
    ]


def _build_redaction_report(state: PipelineState) -> str:
    """Build sensitive-data detection and redaction report."""
    detected = state.get("sensitive_data_detected", False)
    redaction_performed = state.get(
        "redaction_performed",
        False,
    )

    sensitive_types = state.get(
        "sensitive_data_types",
        [],
    )

    lines = [
        "# Redaction Report",
        "",
        f"- Request ID: {_format_value(state.get('request_id'))}",
        f"- Detection status: {'Detected' if detected else 'Not detected'}",
        f"- Redaction performed: {redaction_performed}",
        f"- Safety passed: {state.get('safety_passed', 'N/A')}",
        "",
        "## Sensitive Data Types",
        "",
    ]

    if sensitive_types:
        lines.extend(
            f"- {_format_value(item)}"
            for item in sensitive_types
        )
    else:
        lines.append("- No sensitive data types recorded.")

    lines.extend(
        [
            "",
            "## Safety Information",
            "",
            f"- Safety blocked: {state.get('safety_blocked', False)}",
            f"- Safety reason: {_format_value(state.get('safety_reason'))}",
        ]
    )

    return "\n".join(lines)


def _build_model_comparison_report(
    state: PipelineState,
) -> str:
    """Build model execution comparison report."""
    model_results = state.get("model_results", [])

    lines = [
        "# Model Comparison Report",
        "",
        "| Model | Model Name | Execution Time (s) | Status |",
        "|---|---|---:|---|",
    ]

    for result in model_results:
        provider = _format_value(result.get("provider"))
        model_name = _format_value(result.get("model_name"))

        execution_time = result.get("execution_time", "N/A")

        status = (
            "Failed"
            if result.get("error")
            else "Completed"
        )

        lines.append(
            f"| {provider} | {model_name} | "
            f"{execution_time} | {status} |"
        )

    if not model_results:
        lines.append("| N/A | N/A | N/A | No model results |")

    lines.extend(
        [
            "",
            "## Selected Model",
            "",
            f"- Selected model: {_format_value(state.get('selected_model'))}",
            f"- Comparison result: {_format_value(state.get('comparison_result'))}",
        ]
    )

    return "\n".join(lines)


def _build_json_validation_report(
    state: PipelineState,
) -> str:
    """Build JSON validation report."""
    validation_passed = state.get("validation_passed", False)
    validation_errors = state.get("validation_errors", {})

    lines = [
        "# JSON Validation Report",
        "",
        f"- Overall validation passed: {validation_passed}",
        "",
        "## Validated Responses",
        "",
    ]

    responses = state.get("validated_responses", {})

    if responses:
        for provider, response in responses.items():
            lines.append(f"### {provider}")
            lines.append("")
            lines.append(
                f"- Task: {_format_value(response.get('task'))}"
            )
            lines.append(
                f"- Confidence: {_format_value(response.get('confidence'))}"
            )
            lines.append(
                f"- Summary: {_format_value(response.get('summary'))}"
            )
            lines.append("")
    else:
        lines.append("No validated responses recorded.")

    lines.extend(
        [
            "",
            "## Validation Errors",
            "",
        ]
    )

    if validation_errors:
        for provider, errors in validation_errors.items():
            lines.append(f"### {provider}")

            for error in errors:
                lines.append(f"- {_format_value(error)}")

            lines.append("")
    else:
        lines.append("No validation errors recorded.")

    return "\n".join(lines)


def _build_qa_report(state: PipelineState) -> str:
    """Build QA/QC report."""
    qa_result = state.get("qa_result") or {}

    issues = qa_result.get(
        "issues",
        state.get("qa_issues", []),
    )

    lines = [
        "# QA/QC Audit Report",
        "",
        f"- Request ID: {_format_value(state.get('request_id'))}",
        f"- Task: {_format_value(state.get('task'))}",
        f"- Syntax passed: {qa_result.get('syntax_passed', 'N/A')}",
        f"- Security passed: {qa_result.get('security_passed', 'N/A')}",
        f"- Quality passed: {qa_result.get('quality_passed', 'N/A')}",
        f"- Overall QA passed: {qa_result.get('passed', state.get('qa_passed', 'N/A'))}",
        "",
        "## QA Issues",
        "",
        "| Severity | Category | Description | Suggestion |",
        "|---|---|---|---|",
    ]

    if issues:
        for issue in issues:
            lines.append(
                f"| {_format_value(issue.get('severity'))} "
                f"| {_format_value(issue.get('category'))} "
                f"| {_format_value(issue.get('description'))} "
                f"| {_format_value(issue.get('suggestion'))} |"
            )
    else:
        lines.append("| N/A | N/A | No issues recorded | N/A |")

    lines.extend(
        [
            "",
            "## Final Decision",
            "",
            f"- Decision: {_format_value(state.get('decision'))}",
            f"- Reason: {_format_value(state.get('decision_reason'))}",
            f"- Confidence: {_format_value(state.get('confidence'))}",
        ]
    )

    return "\n".join(lines)


def generate_reports(
    state: PipelineState,
    base_dir: Path | None = None,
) -> dict[str, Any]:
    """
    Generate all audit reports for one pipeline execution.

    Responsibilities:
        - Create a dedicated run report directory.
        - Export audit events to JSON.
        - Generate redaction report.
        - Generate model comparison report.
        - Generate JSON validation report.
        - Generate QA/QC report.

    Does not:
        - Execute pipeline stages.
        - Change pipeline decisions.
        - Perform validation.
        - Modify generated code.
    """
    request_id = state.get("request_id")

    if not request_id:
        raise ValueError(
            "PipelineState must contain request_id to generate reports."
        )

    report_dir = create_run_report_dir(
        request_id=request_id,
        base_dir=base_dir,
    )

    audit_log_path = report_dir / "audit_log.json"

    redaction_report_path = (
        report_dir / "redaction_report.md"
    )

    model_report_path = (
        report_dir / "model_comparison.md"
    )

    validation_report_path = (
        report_dir / "json_validation_report.md"
    )

    qa_report_path = (
        report_dir / "qa_audit_report.md"
    )

    # Export audit events.
    _write_json(
        audit_log_path,
        _build_audit_report(state),
    )

    # Generate Markdown reports.
    _write_markdown(
        redaction_report_path,
        _build_redaction_report(state),
    )

    _write_markdown(
        model_report_path,
        _build_model_comparison_report(state),
    )

    _write_markdown(
        validation_report_path,
        _build_json_validation_report(state),
    )

    _write_markdown(
        qa_report_path,
        _build_qa_report(state),
    )

    return {
        "audit_log_path": str(audit_log_path),
        "report_path": str(report_dir),
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "files": {
            "audit_log": str(audit_log_path),
            "redaction_report": str(redaction_report_path),
            "model_comparison": str(model_report_path),
            "json_validation": str(validation_report_path),
            "qa_audit": str(qa_report_path),
        },
    }
