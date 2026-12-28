
from langgraph.graph import StateGraph, START, END
from src.graph.state import PipelineState
from src.graph.nodes import (
    guard_node, redact_node, prompt_node, model_node,
    validation_node, qa_node, audit_node, blocked_audit_node,
)

def _route_after_guard(state: PipelineState):
    return "blocked" if state.get("blocked") else "continue"

def build_workflow(mock_mode: bool = False):
    graph = StateGraph(PipelineState)
    graph.add_node("input_guard", guard_node)
    graph.add_node("blocked_audit", blocked_audit_node)
    graph.add_node("redact", redact_node)
    graph.add_node("prompt_builder", prompt_node)
    graph.add_node("model_runner", model_node)
    graph.add_node("validator", validation_node)
    graph.add_node("qa_gate", qa_node)
    graph.add_node("audit", audit_node)

    graph.add_edge(START, "input_guard")
    graph.add_conditional_edges(
        "input_guard",
        _route_after_guard,
        {"blocked": "blocked_audit", "continue": "redact"},
    )
    graph.add_edge("blocked_audit", END)
    graph.add_edge("redact", "prompt_builder")
    graph.add_edge("prompt_builder", "model_runner")
    graph.add_edge("model_runner", "validator")
    graph.add_edge("validator", "qa_gate")
    graph.add_edge("qa_gate", "audit")
    graph.add_edge("audit", END)
    return graph.compile()
