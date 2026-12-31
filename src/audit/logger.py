
from datetime import datetime, timezone
from typing import Any

from database.db import get_session
from database.models import AuditLog, PipelineRun
from src.graph.state import AuditEvent, PipelineState


def _utc_timestamp() -> str:
    """Return current UTC timestamp in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat()

def _parse_datetime(value: Any) -> datetime | None:
    """
    Convert an ISO 8601 timestamp string to datetime.

    Supports:
        - datetime objects
        - ISO 8601 strings
        - None

    Returns:
        datetime | None
    """
    if value is None:
        return None

    if isinstance(value, datetime):
        return value

    if isinstance(value, str):
        value = value.strip()

        if not value:
            return None

        # Support ISO 8601 UTC suffix.
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"

        try:
            return datetime.fromisoformat(value)
        except ValueError as exc:
            raise ValueError(
                f"Invalid ISO 8601 datetime: {value}"
            ) from exc

    raise TypeError(
        f"Expected datetime or ISO 8601 string, "
        f"got {type(value).__name__}"
    )

def _build_audit_event(
    stage: str,
    status: str,
    message: str,
    metadata: dict[str, Any] | None = None,
) -> AuditEvent:
    """Build an event following the shared AuditEvent contract."""
    return {
        "timestamp": _utc_timestamp(),
        "stage": stage,
        "status": status,
        "message": message,
        "metadata": metadata or {},
    }


def _sanitize_metadata(
    metadata: dict[str, Any] | None,
) -> dict[str, Any]:
    """
    Remove metadata fields that should not be persisted.

    Do not store raw secrets or redaction mappings in audit logs.
    """
    if not metadata:
        return {}

    sensitive_keys = {
        "password",
        "api_key",
        "secret",
        "access_token",
        "refresh_token",
        "authorization",
        "redaction_mapping",
        "original_input",
        "final_code",
    }

    sanitized: dict[str, Any] = {}

    for key, value in metadata.items():
        if key.lower() in sensitive_keys:
            sanitized[key] = "[REDACTED]"
        else:
            sanitized[key] = value

    return sanitized


def _upsert_pipeline_run(
    session,
    state: PipelineState,
) -> None:
    """Create or update the corresponding pipeline run."""
    request_id = state.get("request_id")

    if not request_id:
        return

    run = (
        session.query(PipelineRun)
        .filter_by(request_id=request_id)
        .first()
    )

    if run is None:
        run = PipelineRun(
            request_id=request_id,
            task=state.get("task", "generate"),
        )
        session.add(run)

    run.user_id = state.get("user_id")
    run.task = state.get("task", "generate")
    run.programming_language = state.get(
        "programming_language"
    )
    run.status = state.get("status", "running")
    run.decision = state.get("decision")
    run.selected_model = state.get("selected_model")
    run.confidence = state.get("confidence")
    run.error_message = state.get("error_message")
    run.started_at = _parse_datetime(state.get("started_at"))
    run.completed_at = _parse_datetime(state.get("completed_at"))

    # Store the original input only when explicitly allowed.
    # Prefer the redacted processed input for audit persistence.
    run.original_input = state.get("processed_input")

    run.final_summary = state.get("final_summary")
    run.final_code = state.get("final_code")

    run.metadata_json = _sanitize_metadata(
        state.get("metadata")
    )


def log_event(
    state: PipelineState,
    stage: str,
    status: str,
    message: str,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Record a pipeline audit event.

    Responsibilities:
        - Build an AuditEvent.
        - Append the event to PipelineState.
        - Persist the event in the database.
        - Synchronize PipelineRun information.

    Does not:
        - Generate reports.
        - Make pipeline decisions.
        - Execute model requests.
        - Store raw secrets or redaction mappings.
    """
    if not stage.strip():
        raise ValueError("Audit stage must not be empty.")

    if not status.strip():
        raise ValueError("Audit status must not be empty.")

    if not message.strip():
        raise ValueError("Audit message must not be empty.")

    request_id = state.get("request_id")

    safe_metadata = _sanitize_metadata(metadata)

    event = _build_audit_event(
        stage=stage,
        status=status,
        message=message,
        metadata=safe_metadata,
    )

    # LangGraph state uses operator.add for audit_events.
    # Return only the new event, not the entire existing list.
    update: dict[str, Any] = {
        "audit_events": [event],
    }

    if not request_id:
        return update

    with get_session() as session:
        _upsert_pipeline_run(session, state)

        audit_log = AuditLog(
            request_id=request_id,
            timestamp=datetime.fromisoformat(
                event["timestamp"]
            ),
            stage=event["stage"],
            status=event["status"],
            message=event["message"],
            metadata_json=event["metadata"],
        )

        session.add(audit_log)

    return update


def log_pipeline_completion(
    state: PipelineState,
) -> dict[str, Any]:
    """Record the final pipeline execution result."""
    decision = state.get("decision", "unknown")

    return log_event(
        state=state,
        stage="pipeline",
        status=state.get("status", "completed"),
        message=f"Pipeline execution finished with decision: {decision}.",
        metadata={
            "task": state.get("task"),
            "decision": decision,
            "selected_model": state.get("selected_model"),
            "confidence": state.get("confidence"),
        },
    )
