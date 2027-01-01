
from uuid import uuid4

import streamlit as st

from src.graph.builder import build_graph


st.title("🤖 Coding Assistant")
st.caption("Generate, debug and review code with AI")

st.divider()


# ============================================================
# PIPELINE INITIALIZATION
# ============================================================

@st.cache_resource
def get_pipeline():
    """Build and cache the compiled LangGraph pipeline."""
    return build_graph()


pipeline = get_pipeline()


# ============================================================
# USER INPUT
# ============================================================

task_labels = {
    "Generate": "generate",
    "Debug": "debug",
    "Review": "review",
}

languages = [
    "python",
    "java",
    "javascript",
    "typescript",
    "c",
    "cpp",
    "csharp",
    "go",
    "sql",
]

with st.form("coding_assistant_form"):
    st.subheader("Coding Request")

    task_label = st.selectbox(
        "Task",
        options=list(task_labels.keys()),
    )

    language = st.selectbox(
        "Programming Language",
        options=languages,
    )

    user_input = st.text_area(
        "Your request",
        height=220,
        placeholder=(
            "Describe what you want the AI assistant to do..."
        ),
    )

    uploaded_code = st.text_area(
        "Existing code (optional)",
        height=180,
        placeholder=(
            "Paste existing code here for debugging or review."
        ),
    )

    st.subheader("Model Configuration")

    selected_models = st.multiselect(
        "Select AI providers",
        options=["gemini", "groq"],
        default=["gemini", "groq"],
    )

    redaction_enabled = st.checkbox(
        "Enable sensitive data redaction",
        value=True,
    )

    submit = st.form_submit_button(
        "🚀 Run Pipeline",
        type="primary",
        use_container_width=True,
    )


# ============================================================
# BUILD PIPELINE REQUEST
# ============================================================

if submit:
    if not user_input.strip():
        st.error("Please enter a coding request.")

    elif not selected_models:
        st.error("Please select at least one AI provider.")

    else:
        task = task_labels[task_label]

        combined_input = user_input.strip()

        if uploaded_code.strip():
            combined_input += (
                "\n\nExisting code:\n"
                + uploaded_code.strip()
            )

        initial_state = {
            "request_id": str(uuid4()),
            "user_id": "streamlit_user",
            "task": task,
            "original_input": combined_input,
            "processed_input": combined_input,
            "programming_language": language,
            "selected_models": selected_models,
            "redaction_enabled": redaction_enabled,
            "status": "pending",
            "retry_count": 0,
        }

        try:
            with st.spinner(
                "Running SAFE AI pipeline..."
            ):
                result = pipeline.invoke(initial_state)

            st.session_state["last_pipeline_result"] = result

            st.success("Pipeline execution finished.")

        except Exception as exc:
            st.error(
                f"Pipeline execution failed: {exc}"
            )


# ============================================================
# DISPLAY RESULT
# ============================================================

result = st.session_state.get(
    "last_pipeline_result"
)

if result:
    st.divider()
    st.subheader("Pipeline Result")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Status",
        result.get("status", "N/A"),
    )

    col2.metric(
        "Decision",
        (result.get("decision") or "N/A").upper(),
    )

    col3.metric(
        "Selected Model",
        result.get("selected_model", "N/A"),
    )

    st.markdown("### Summary")

    st.write(
        result.get("final_summary")
        or result.get("decision_reason")
        or "No summary available."
    )

    final_code = result.get("final_code", "")

    if final_code:
        st.markdown("### Generated Code")

        st.code(
            final_code,
            language=result.get(
                "programming_language",
                "text",
            ),
        )

        st.download_button(
            "Download Code",
            data=final_code,
            file_name="generated_code.txt",
            mime="text/plain",
        )

    st.markdown("### QA Results")

    qa_result = result.get("qa_result") or {}

    def format_qa_metric(value):
        if value is None:
            return "N/A"
        return "PASS" if value else "FAIL"

    qa_col1, qa_col2, qa_col3 = st.columns(3)

    qa_col1.metric(
        "Syntax",
        format_qa_metric(qa_result.get("syntax_passed")),
    )

    qa_col2.metric(
        "Security",
        format_qa_metric(qa_result.get("security_passed")),
    )

    qa_col3.metric(
        "Quality",
        format_qa_metric(qa_result.get("quality_passed")),
    )


    issues = result.get(
        "final_issues",
        qa_result.get("issues", []),
    )

    if issues:
        st.markdown("### Detected Issues")

        for index, issue in enumerate(issues, start=1):
            with st.expander(
                f"{index}. {issue.get('severity', 'unknown').upper()} - "
                f"{issue.get('category', 'other')}"
            ):
                st.write(issue.get("description"))
                st.markdown(
                    f"**Suggestion:** {issue.get('suggestion')}"
                )
    else:
        st.success("No QA issues recorded.")

    if result.get("report_path"):
        st.info(
            f"Reports generated at: {result['report_path']}"
        )
