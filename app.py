
import streamlit as st

from database.db import init_db


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="SAFE AI Coding Assistant",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# APPLICATION INITIALIZATION
# ============================================================

@st.cache_resource
def initialize_application() -> bool:
    """
    Initialize shared application resources.

    Responsibilities:
        - Initialize database tables.
        - Prepare application resources.

    Does not:
        - Execute pipeline.
        - Initialize model providers.
        - Modify user requests.
    """
    init_db()
    return True


try:
    initialize_application()
except Exception as exc:
    st.error(f"Application initialization failed: {exc}")
    st.stop()


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:
    st.title("🛡️ SAFE AI")
    st.caption("Safe AI Coding Assistant Pipeline")

    st.divider()

    st.markdown(
        """
        ### Navigation

        - Dashboard
        - Coding Assistant
        - Pipeline Monitor
        - Prompt Library
        - Model Comparison
        - Audit Logs
        """
    )

    st.divider()

    st.caption("SAFE AI Coding Assistant Pipeline")
    st.caption("Version 1.0.0")


# ============================================================
# HOME PAGE
# ============================================================

st.title("🛡️ SAFE AI Coding Assistant")

st.markdown(
    """
    Welcome to the **SAFE AI Coding Assistant Pipeline**.

    An AI-powered coding assistant that combines multiple
    language models with input validation, data redaction,
    JSON validation, security analysis, code quality checks,
    and audit logging.
    """
)

st.divider()

col1, col2, col3 = st.columns(3)

with col1:
    st.info(
        "**AI Providers**\n\nGemini and Groq"
    )

with col2:
    st.info(
        "**QA/QC**\n\nSyntax, Security, Quality"
    )

with col3:
    st.info(
        "**Audit**\n\nTraceable execution history"
    )

st.subheader("Pipeline workflow")

st.code(
    """
User Request
    ↓
Input Guard
    ↓
Data Redaction & Safety
    ↓
Prompt Builder
    ↓
Gemini / Groq
    ↓
JSON Validation
    ↓
Response Selection
    ↓
Syntax / Security / Quality Checks
    ↓
Accept / Fix / Reject
    ↓
Audit & Reports
    """,
    language="text",
)

st.success(
    "Application initialized successfully."
)
