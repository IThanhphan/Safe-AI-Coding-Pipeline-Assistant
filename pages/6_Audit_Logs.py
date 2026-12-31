
import json

import pandas as pd
import streamlit as st

from sqlalchemy import func

from database.db import get_session
from database.models import AuditLog, PipelineRun


st.title("📋 Audit Logs")
st.caption("Track and inspect pipeline execution events")

st.divider()


# ============================================================
# LOAD AUDIT DATA
# ============================================================

def load_audit_data():
    """Load audit records and pipeline request IDs."""
    with get_session() as session:
        total_events = (
            session.query(func.count(AuditLog.id))
            .scalar() or 0
        )

        request_ids = [
            row[0]
            for row in (
                session.query(PipelineRun.request_id)
                .order_by(PipelineRun.created_at.desc())
                .all()
            )
        ]

        stages = [
            row[0]
            for row in (
                session.query(AuditLog.stage)
                .distinct()
                .order_by(AuditLog.stage)
                .all()
            )
        ]

        return total_events, request_ids, stages


def search_audit_logs(
    request_id: str | None = None,
    stage: str | None = None,
    status: str | None = None,
    limit: int = 200,
):
    """Query audit logs using the selected filters."""
    with get_session() as session:
        query = session.query(AuditLog)

        if request_id and request_id != "All":
            query = query.filter(
                AuditLog.request_id == request_id
            )

        if stage and stage != "All":
            query = query.filter(
                AuditLog.stage == stage
            )

        if status and status != "All":
            query = query.filter(
                AuditLog.status == status
            )

        logs = (
            query.order_by(
                AuditLog.timestamp.desc()
            )
            .limit(limit)
            .all()
        )

        return [
            {
                "id": log.id,
                "request_id": log.request_id,
                "timestamp": log.timestamp,
                "stage": log.stage,
                "status": log.status,
                "message": log.message,
                "metadata": log.metadata_json or {},
            }
            for log in logs
        ]


try:
    total_events, request_ids, stages = load_audit_data()
except Exception as exc:
    st.error(f"Cannot load audit information: {exc}")
    st.stop()


# ============================================================
# SUMMARY
# ============================================================

col1, col2 = st.columns(2)

col1.metric("Total Audit Events", total_events)
col2.metric("Pipeline Requests", len(request_ids))


# ============================================================
# FILTERS
# ============================================================

st.divider()
st.subheader("Search and Filter")

col1, col2, col3 = st.columns(3)

with col1:
    selected_request = st.selectbox(
        "Request ID",
        ["All"] + request_ids,
    )

with col2:
    selected_stage = st.selectbox(
        "Stage",
        ["All"] + stages,
    )

with col3:
    selected_status = st.selectbox(
        "Status",
        [
            "All",
            "completed",
            "failed",
            "blocked",
            "running",
        ],
    )


# ============================================================
# SEARCH
# ============================================================

try:
    logs = search_audit_logs(
        request_id=selected_request,
        stage=selected_stage,
        status=selected_status,
    )
except Exception as exc:
    st.error(f"Audit search failed: {exc}")
    st.stop()


# ============================================================
# DISPLAY LOGS
# ============================================================

st.divider()
st.subheader("Audit Event History")

if logs:
    display_data = [
        {
            "ID": log["id"],
            "Request ID": log["request_id"],
            "Timestamp": log["timestamp"],
            "Stage": log["stage"],
            "Status": log["status"],
            "Message": log["message"],
        }
        for log in logs
    ]

    st.dataframe(
        pd.DataFrame(display_data),
        use_container_width=True,
        hide_index=True,
    )

    # Export current filtered results.
    export_data = json.dumps(
        logs,
        ensure_ascii=False,
        indent=4,
        default=str,
    )

    st.download_button(
        "Download Audit Logs (JSON)",
        data=export_data,
        file_name="audit_logs.json",
        mime="application/json",
    )

    # Detailed event inspection.
    st.divider()
    st.subheader("Event Details")

    selected_log_id = st.selectbox(
        "Select Audit Event",
        [log["id"] for log in logs],
    )

    selected_log = next(
        log for log in logs
        if log["id"] == selected_log_id
    )

    st.write("**Request ID:**", selected_log["request_id"])
    st.write("**Timestamp:**", selected_log["timestamp"])
    st.write("**Stage:**", selected_log["stage"])
    st.write("**Status:**", selected_log["status"])
    st.write("**Message:**", selected_log["message"])

    st.markdown("### Metadata")

    st.json(selected_log["metadata"])

else:
    st.info("No audit events match the selected filters.")


if st.button("Refresh Audit Logs"):
    st.rerun()
