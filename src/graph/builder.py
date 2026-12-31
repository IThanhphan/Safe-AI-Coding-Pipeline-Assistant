
from langgraph.graph import END, START, StateGraph

from src.graph.state import PipelineState

from src.graph.nodes import (
    initialize_pipeline,
    input_guard_node,
    redaction_node,
    prompt_builder_node,
    model_runner_node,
    json_validation_node,
    select_response_node,
    syntax_check_node,
    security_check_node,
    quality_check_node,
    decision_node,
    blocked_node,
    failure_node,
    audit_node,
    report_node,
)

from src.graph.edges import (
    route_after_initialization,
    route_after_input_guard,
    route_after_redaction,
    route_after_prompt_builder,
    route_after_model_runner,
    route_after_json_validation,
    route_after_response_selection,
    route_after_qa,
    route_after_decision,
)


# ============================================================
# GRAPH NODE REGISTRATION
# ============================================================

def _register_nodes(
    graph: StateGraph,
) -> None:
    """Register all pipeline nodes."""

    graph.add_node(
        "initialize",
        initialize_pipeline,
    )

    graph.add_node(
        "input_guard",
        input_guard_node,
    )

    graph.add_node(
        "redaction",
        redaction_node,
    )

    graph.add_node(
        "prompt_builder",
        prompt_builder_node,
    )

    graph.add_node(
        "model_runner",
        model_runner_node,
    )

    graph.add_node(
        "json_validation",
        json_validation_node,
    )

    graph.add_node(
        "response_selection",
        select_response_node,
    )

    graph.add_node(
        "syntax_check",
        syntax_check_node,
    )

    graph.add_node(
        "security_check",
        security_check_node,
    )

    graph.add_node(
        "quality_check",
        quality_check_node,
    )

    graph.add_node(
        "decision",
        decision_node,
    )

    graph.add_node(
        "blocked",
        blocked_node,
    )

    graph.add_node(
        "failure",
        failure_node,
    )

    graph.add_node(
        "audit",
        audit_node,
    )

    graph.add_node(
        "report",
        report_node,
    )


# ============================================================
# GRAPH EDGE CONFIGURATION
# ============================================================

def _register_edges(
    graph: StateGraph,
) -> None:
    """Connect pipeline nodes and configure conditional routing."""

    # --------------------------------------------------------
    # START -> INITIALIZATION
    # --------------------------------------------------------

    graph.add_edge(
        START,
        "initialize",
    )

    # --------------------------------------------------------
    # INITIALIZATION -> INPUT GUARD / FAILURE
    # --------------------------------------------------------

    graph.add_conditional_edges(
        "initialize",
        route_after_initialization,
        {
            "input_guard": "input_guard",
            "failure": "failure",
        },
    )

    # --------------------------------------------------------
    # INPUT GUARD -> REDACTION / BLOCKED / FAILURE
    # --------------------------------------------------------

    graph.add_conditional_edges(
        "input_guard",
        route_after_input_guard,
        {
            "redaction": "redaction",
            "blocked": "blocked",
            "failure": "failure",
        },
    )

    # --------------------------------------------------------
    # REDACTION -> PROMPT BUILDER / BLOCKED / FAILURE
    # --------------------------------------------------------

    graph.add_conditional_edges(
        "redaction",
        route_after_redaction,
        {
            "prompt_builder": "prompt_builder",
            "blocked": "blocked",
            "failure": "failure",
        },
    )

    # --------------------------------------------------------
    # PROMPT BUILDER -> MODEL RUNNER / FAILURE
    # --------------------------------------------------------

    graph.add_conditional_edges(
        "prompt_builder",
        route_after_prompt_builder,
        {
            "model_runner": "model_runner",
            "failure": "failure",
        },
    )

    # --------------------------------------------------------
    # MODEL RUNNER -> JSON VALIDATION / FAILURE
    # --------------------------------------------------------

    graph.add_conditional_edges(
        "model_runner",
        route_after_model_runner,
        {
            "json_validation": "json_validation",
            "failure": "failure",
        },
    )

    # --------------------------------------------------------
    # JSON VALIDATION -> RESPONSE SELECTION / FAILURE
    # --------------------------------------------------------

    graph.add_conditional_edges(
        "json_validation",
        route_after_json_validation,
        {
            "response_selection": "response_selection",
            "failure": "failure",
        },
    )

    # --------------------------------------------------------
    # RESPONSE SELECTION -> SYNTAX CHECK / FAILURE
    # --------------------------------------------------------

    graph.add_conditional_edges(
        "response_selection",
        route_after_response_selection,
        {
            "syntax_check": "syntax_check",
            "failure": "failure",
        },
    )

    # --------------------------------------------------------
    # QA SEQUENCE
    # --------------------------------------------------------

    graph.add_edge(
        "syntax_check",
        "security_check",
    )

    graph.add_edge(
        "security_check",
        "quality_check",
    )

    graph.add_conditional_edges(
        "quality_check",
        route_after_qa,
        {
            "decision": "decision",
            "failure": "failure",
        },
    )

    # --------------------------------------------------------
    # DECISION -> AUDIT / FAILURE
    # --------------------------------------------------------

    graph.add_conditional_edges(
        "decision",
        route_after_decision,
        {
            "audit": "audit",
            "failure": "failure",
        },
    )

    # --------------------------------------------------------
    # BLOCKED / FAILURE -> AUDIT
    # --------------------------------------------------------

    graph.add_edge(
        "blocked",
        "audit",
    )

    graph.add_edge(
        "failure",
        "audit",
    )

    # --------------------------------------------------------
    # AUDIT -> REPORT -> END
    # --------------------------------------------------------

    graph.add_edge(
        "audit",
        "report",
    )

    graph.add_edge(
        "report",
        END,
    )


# ============================================================
# GRAPH BUILDER
# ============================================================

def build_graph():
    """
    Build and compile the SAFE AI CODING ASSISTANT PIPELINE.

    Returns:
        Compiled LangGraph application.

    Responsibilities:
        - Initialize StateGraph.
        - Register pipeline nodes.
        - Configure normal edges.
        - Configure conditional routing.
        - Compile the graph.

    Does not:
        - Execute the pipeline.
        - Initialize user input.
        - Call LLM providers directly.
        - Make decisions outside the graph nodes.
    """
    graph = StateGraph(PipelineState)

    _register_nodes(graph)
    _register_edges(graph)

    return graph.compile()


# ============================================================
# COMPILED PIPELINE INSTANCE
# ============================================================

pipeline = build_graph()
