
import pandas as pd
import plotly.express as px
import streamlit as st

from sqlalchemy import func

from database.db import get_session
from database.models import PipelineRun


st.title("📊 Dashboard")
st.caption("Overview of SAFE AI Coding Assistant Pipeline")

st.divider()


def load_dashboard_data():
    """Load pipeline statistics from database."""
    with get_session() as session:
        total = session.query(func.count(PipelineRun.id)).scalar() or 0

        completed = (
            session.query(func.count(PipelineRun.id))
            .filter(PipelineRun.status == "completed")
            .scalar() or 0
        )

        failed = (
            session.query(func.count(PipelineRun.id))
            .filter(PipelineRun.status == "failed")
            .scalar() or 0
        )

        decisions = dict(
            session.query(
                PipelineRun.decision,
                func.count(PipelineRun.id),
            )
            .filter(PipelineRun.decision.isnot(None))
            .group_by(PipelineRun.decision)
            .all()
        )

        recent_runs = (
            session.query(PipelineRun)
            .order_by(PipelineRun.created_at.desc())
            .limit(10)
            .all()
        )

        recent_data = [
            {
                "Request ID": run.request_id,
                "Task": run.task,
                "Status": run.status,
                "Decision": run.decision or "N/A",
                "Model": run.selected_model or "N/A",
                "Created": run.created_at,
            }
            for run in recent_runs
        ]

    return {
        "total": total,
        "completed": completed,
        "failed": failed,
        "decisions": decisions,
        "recent": recent_data,
    }


try:
    data = load_dashboard_data()
except Exception as exc:
    st.error(f"Cannot load dashboard data: {exc}")
    st.stop()


# ============================================================
# KPI CARDS
# ============================================================

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Runs", data["total"])
col2.metric("Completed", data["completed"])
col3.metric("Failed", data["failed"])
col4.metric(
    "Success Rate",
    f"{data['completed'] / data['total'] * 100:.1f}%"
    if data["total"] else "0%",
)

st.divider()


# ============================================================
# DECISION STATISTICS
# ============================================================

st.subheader("Decision Statistics")

decision_data = [
    {"Decision": decision.capitalize(), "Count": count}
    for decision, count in data["decisions"].items()
]

if decision_data:
    df = pd.DataFrame(decision_data)

    col1, col2 = st.columns(2)

    with col1:
        fig = px.pie(
            df,
            names="Decision",
            values="Count",
            title="Decision Distribution",
            hole=0.4,
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.bar(
            df,
            x="Decision",
            y="Count",
            title="Decision Count",
            text_auto=True,
        )
        st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No decision data available yet.")


# ============================================================
# RECENT PIPELINE RUNS
# ============================================================

st.divider()
st.subheader("Recent Pipeline Runs")

if data["recent"]:
    st.dataframe(
        pd.DataFrame(data["recent"]),
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("No pipeline runs found.")

if st.button("Refresh Dashboard"):
    st.rerun()
