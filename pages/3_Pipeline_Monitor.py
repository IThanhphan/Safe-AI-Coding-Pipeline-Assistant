
import streamlit as st

from database.db import get_session
from database.models import PipelineRun


st.title("⚙️ Pipeline Monitor")
st.caption("Monitor pipeline execution and processing status")

st.divider()


# ============================================================
# LOAD PIPELINE RUNS
# ============================================================

def load_pipeline_runs(limit: int = 50):
    """Load recent pipeline executions."""
    with get_session() as session:
        runs = (
            session.query(PipelineRun)
            .order_by(PipelineRun.created_at.desc())
            .limit(limit)
            .all()
        )

        return [
            {
                "request_id": run.request_id,
                "task": run.task,
                "status": run.status,
                "decision": run.decision,
                "model": run.selected_model,
                "started_at": run.started_at,
                "completed_at": run.completed_at,
                "created_at": run.created_at,
                "error": run.error_message,
            }
            for run in runs
        ]


try:
    runs = load_pipeline_runs()
except Exception as exc:
    st.error(f"Cannot load pipeline runs: {exc}")
    st.stop()


# ============================================================
# FILTERS
# ============================================================

col1, col2 = st.columns(2)

with col1:
    status_filter = st.selectbox(
        "Filter by status",
        ["All", "completed", "failed", "running", "blocked"],
    )

with col2:
    task_filter = st.selectbox(
        "Filter by task",
        ["All", "generate", "debug", "review"],
    )


filtered_runs = runs

if status_filter != "All":
    filtered_runs = [
        run for run in filtered_runs
        if run["status"] == status_filter
    ]

if task_filter != "All":
    filtered_runs = [
        run for run in filtered_runs
        if run["task"] == task_filter
    ]


# ============================================================
# RUN TABLE
# ============================================================

st.subheader("Pipeline Execution History")

if filtered_runs:
    st.dataframe(
        filtered_runs,
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("No matching pipeline executions found.")


# ============================================================
# SELECT PIPELINE RUN
# ============================================================

st.divider()
st.subheader("Pipeline Run Details")

run_ids = [
    run["request_id"]
    for run in filtered_runs
]

if run_ids:
    selected_id = st.selectbox(
        "Select Request ID",
        run_ids,
    )

    selected_run = next(
        run for run in filtered_runs
        if run["request_id"] == selected_id
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Task", selected_run["task"])
    col2.metric("Status", selected_run["status"])
    col3.metric(
        "Decision",
        selected_run["decision"] or "N/A",
    )

    st.markdown("### Execution Information")

    st.write("**Request ID:**", selected_run["request_id"])
    st.write("**Model:**", selected_run["model"] or "N/A")
    st.write("**Started at:**", selected_run["started_at"])
    st.write("**Completed at:**", selected_run["completed_at"])

    if selected_run["error"]:
        st.error(selected_run["error"])

    last_result = st.session_state.get(
        "last_pipeline_result"
    )

    if (
        last_result
        and last_result.get("request_id") == selected_id
    ):
        st.markdown("### Current Session Stage History")

        events = last_result.get("audit_events", [])

        if events:
            for event in events:
                status = event.get("status", "unknown")

                icon = (
                    "✅" if status == "completed"
                    else "❌" if status == "failed"
                    else "⏳"
                )

                st.write(
                    f"{icon} **{event.get('stage')}** — "
                    f"{event.get('message')}"
                )
        else:
            st.info("No in-memory audit events available.")
    else:
        st.caption(
            "Detailed stage history is not available in this session. "
            "See Audit Logs for persisted events."
        )
else:
    st.info("Run the Coding Assistant to create a pipeline execution.")

if st.button("Refresh Monitor"):
    st.rerun()
