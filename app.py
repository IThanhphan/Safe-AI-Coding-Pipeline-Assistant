
import json
import os
import streamlit as st
from dotenv import load_dotenv

from src.graph.workflow import build_workflow

load_dotenv()

st.set_page_config(
    page_title="Safe AI Coding Assistant",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
    div[data-testid="stMetric"] {background: rgba(120,120,120,.08); padding: 12px; border-radius: 10px;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🛡️ Safe AI Coding Assistant")
st.caption("Guard → Redact → Prompt → Multi-model LLM → Validate → QA/QC → Audit")

with st.sidebar:
    st.header("Pipeline settings")
    task_type = st.selectbox("Task type", ["debug", "review", "generate"])
    mock_mode = st.toggle(
        "Mock mode (no API calls)",
        value=os.getenv("MOCK_MODE", "true").lower() == "true",
        help="Use deterministic mock responses to explore the pipeline without API keys.",
    )
    st.info("Never submit confidential company data or real secrets.")
    st.markdown("---")
    st.markdown("**Models**")
    st.caption("Live mode uses configured Gemini and/or OpenAI credentials from `.env`.")

col1, col2 = st.columns([1.35, 1])
with col1:
    st.subheader("Developer request")
    request_text = st.text_area(
        "Describe the task, include code or logs if needed",
        height=300,
        placeholder="Example: Review this Java Spring Boot service and identify logic, security and maintainability issues...",
    )
    language = st.selectbox("Programming language", ["Java", "Python", "JavaScript", "TypeScript", "Other"])
    run_clicked = st.button("▶ Run safe pipeline", type="primary", use_container_width=True)

with col2:
    st.subheader("How this run is processed")
    st.markdown(
        """
        1. **Input Guard** checks empty/oversized input and basic unsafe patterns.
        2. **Classify & Redact** masks common secrets and personal data.
        3. **Prompt Builder** loads a versioned task template.
        4. **Model Runner** calls configured LLMs.
        5. **Validator** checks the response JSON against a schema.
        6. **QA/QC** classifies issues and assigns Accept/Fix/Reject.
        7. **Audit** writes a JSONL record to `logs/audit.jsonl`.
        """
    )
    st.warning("The MVP does not execute generated code. Code execution must be isolated in a sandbox.")

if run_clicked:
    if not request_text.strip():
        st.error("Please enter a developer request.")
        st.stop()

    workflow = build_workflow(mock_mode=mock_mode)
    with st.spinner("Running the pipeline..."):
        try:
            result = workflow.invoke(
                {
                    "request_text": request_text,
                    "task_type": task_type,
                    "language": language,
                    "mock_mode": mock_mode,
                    "errors": [],
                    "model_results": [],
                    "validation_results": [],
                    "qa_results": [],
                }
            )
        except Exception as exc:
            st.exception(exc)
            st.stop()

    st.markdown("---")
    st.header("Pipeline result")

    if result.get("blocked"):
        st.error("⛔ Pipeline blocked")
        st.write(result.get("blocked_reason", "Input was blocked by the guard."))
    else:
        decisions = [item.get("decision", "REJECT") for item in result.get("qa_results", [])]
        overall = "ACCEPT" if decisions and all(x == "ACCEPT" for x in decisions) else (
            "FIX" if any(x == "FIX" for x in decisions) else "REJECT"
        )
        metric1, metric2, metric3 = st.columns(3)
        metric1.metric("Models executed", len(result.get("model_results", [])))
        metric2.metric("Valid JSON responses", sum(1 for x in result.get("validation_results", []) if x.get("valid")))
        metric3.metric("Final decision", overall)

        tabs = st.tabs(["Model outputs", "Validation & QA", "Security", "Audit / Raw state"])
        with tabs[0]:
            for item in result.get("model_results", []):
                with st.expander(f'{item.get("model")} — {item.get("provider")}', expanded=True):
                    if item.get("error"):
                        st.error(item["error"])
                    st.code(item.get("raw_output", ""), language="json")
        with tabs[1]:
            st.subheader("JSON validation")
            st.json(result.get("validation_results", []))
            st.subheader("QA/QC decisions")
            st.json(result.get("qa_results", []))
        with tabs[2]:
            st.write("**Redacted input**")
            st.code(result.get("sanitized_input", ""))
            st.write("**Redaction events**")
            st.json(result.get("redaction_events", []))
        with tabs[3]:
            st.write("**Run ID**", result.get("run_id"))
            st.write("**Prompt version**", result.get("prompt_version"))
            st.write("**Errors**")
            st.json(result.get("errors", []))
            st.download_button(
                "Download run result (JSON)",
                data=json.dumps(result, ensure_ascii=False, indent=2, default=str),
                file_name=f'{result.get("run_id", "pipeline-run")}.json',
                mime="application/json",
            )

st.markdown("---")
st.caption("Safe AI Coding Assistant Pipeline · MVP · Human review remains required.")
