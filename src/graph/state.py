import operator
from typing import Annotated, Any, Literal, TypedDict

# ============================================================
# TYPE DEFINITIONS
# ============================================================
TaskType = Literal["generate", "debug", "review"]

PipelineStatus = Literal[
    "pending",
    "running",
    "completed",
    "failed",
    "blocked",
]

DecisionType = Literal[
    "accept",
    "fix",
    "reject",
]

ModelProvider = Literal[
    "gemini",
    "groq",
]

ConfidenceLevel = Literal[
    "low",
    "medium",
    "high",
]

IssueSeverity = Literal[
    "critical",
    "high",
    "medium",
    "low",
    "info",
]

IssueCategory = Literal[
    "security",
    "bug",
    "performance",
    "maintainability",
    "readability",
    "best_practice",
    "other",
]


# ============================================================
# DATA STRUCTURES
# ============================================================

class PipelineIssue(TypedDict):
    """Represents an issue detected during QA or code review."""

    severity: IssueSeverity
    category: IssueCategory
    description: str
    suggestion: str


class ModelResult(TypedDict, total=False):
    """Stores the response returned by an LLM provider."""

    provider: ModelProvider
    model_name: str
    raw_response: str
    parsed_response: dict[str, Any]
    execution_time: float
    error: str


class QAResult(TypedDict, total=False):
    """Stores the result of code quality checks."""

    syntax_passed: bool
    security_passed: bool
    quality_passed: bool
    passed: bool
    issues: list[PipelineIssue]
    details: dict[str, Any]


class AuditEvent(TypedDict, total=False):
    """Represents an event recorded during pipeline execution."""

    timestamp: str
    stage: str
    status: str
    message: str
    metadata: dict[str, Any]


# ============================================================
# PIPELINE STATE
# ============================================================

class PipelineState(TypedDict, total=False):
    """
    Shared state used by all nodes in the SAFE AI Coding Assistant.

    Nodes read the state and return partial updates.
    LangGraph merges those updates into the shared state.
    """

    # --------------------------------------------------------
    # 1. REQUEST INFORMATION
    # --------------------------------------------------------

    request_id: str
    user_id: str
    task: TaskType

    original_input: str
    processed_input: str

    programming_language: str
    input_metadata: dict[str, Any]

    # --------------------------------------------------------
    # 2. PIPELINE STATUS
    # --------------------------------------------------------

    status: PipelineStatus
    current_stage: str
    started_at: str
    completed_at: str
    error_message: str

    # --------------------------------------------------------
    # 3. INPUT GUARD
    # --------------------------------------------------------

    guard_passed: bool
    guard_blocked: bool
    guard_reason: str
    guard_issues: list[str]

    # --------------------------------------------------------
    # 4. REDACTION / SAFETY CHECK
    # --------------------------------------------------------

    redaction_enabled: bool
    redaction_performed: bool

    sensitive_data_detected: bool
    sensitive_data_types: list[str]
    redaction_mapping: dict[str, str]

    safety_passed: bool
    safety_blocked: bool
    safety_reason: str
    safety_categories: list[str]

    # --------------------------------------------------------
    # 5. PROMPT BUILDING
    # --------------------------------------------------------

    prompt_version: str
    prompt_template: str
    final_prompt: str

    # --------------------------------------------------------
    # 6. MODEL EXECUTION
    # --------------------------------------------------------

    selected_models: list[ModelProvider]
    model_results: Annotated[list[ModelResult], operator.add]

    # --------------------------------------------------------
    # 7. JSON VALIDATION
    # --------------------------------------------------------

    raw_model_outputs: dict[str, str]
    validated_responses: dict[str, dict[str, Any]]

    validation_passed: dict[str, bool]
    validation_errors: dict[str, list[str]]

    # --------------------------------------------------------
    # 8. MODEL COMPARISON
    # --------------------------------------------------------

    comparison_result: dict[str, Any]
    selected_model: str
    selected_response: dict[str, Any]

    # --------------------------------------------------------
    # 9. QA / QC
    # --------------------------------------------------------

    generated_code: str
    qa_result: QAResult
    qa_passed: bool
    qa_issues: list[PipelineIssue]

    # --------------------------------------------------------
    # 10. DECISION
    # --------------------------------------------------------

    decision: DecisionType
    decision_reason: str
    requires_fix: bool
    retry_count: int

    # --------------------------------------------------------
    # 11. FINAL OUTPUT
    # --------------------------------------------------------

    final_summary: str
    final_code: str
    final_issues: list[PipelineIssue]
    confidence: ConfidenceLevel

    # --------------------------------------------------------
    # 12. AUDIT LOGGING
    # --------------------------------------------------------

    audit_events: Annotated[list[AuditEvent], operator.add]
    audit_log_path: str
    report_path: str

    # --------------------------------------------------------
    # 13. METADATA
    # --------------------------------------------------------

    metadata: dict[str, Any]
