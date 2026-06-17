from langgraph.graph import StateGraph, END
from agents.state import OrchestratorState
from agents.nodes.planner import planner_node
from agents.nodes.coder import coder_node
from agents.nodes.reviewer import reviewer_node
from agents.nodes.verifier import verifier_node


def dispatch_node(state: OrchestratorState) -> dict:
    return {}


def route_from_dispatch(state: OrchestratorState) -> str:
    stage = (state.get("stage") or "planning").lower()
    if stage == "planning":
        return "planner"
    if stage == "coding":
        return "coder"
    if stage == "reviewing":
        return "reviewer"
    if stage == "verifying":
        return "verifier"
    return END


def route_after_planner(state: OrchestratorState) -> str:
    stage = state.get("stage")
    if stage in {"blocked", "failed", "done"}:
        return END
    return "coder"


def route_after_coder(state: OrchestratorState) -> str:
    stage = state.get("stage")
    if stage in {"blocked", "failed", "done"}:
        return END
    if stage == "coding":
        return "coder"
    return "reviewer"


def route_after_reviewer(state: OrchestratorState) -> str:
    stage = state.get("stage")
    if stage in {"blocked", "failed", "done"}:
        return END
    if stage == "coding":
        return "coder"
    return "verifier"


def route_after_verifier(state: OrchestratorState) -> str:
    stage = state.get("stage")
    if stage in {"blocked", "failed", "done"}:
        return END
    if stage == "coding":
        return "coder"
    if stage == "reviewing":
        return "reviewer"
    if stage == "verifying":
        return "verifier"
    return END


def build_graph():
    builder = StateGraph(OrchestratorState)

    # Add nodes
    builder.add_node("dispatch", dispatch_node)
    builder.add_node("planner", planner_node)
    builder.add_node("coder", coder_node)
    builder.add_node("reviewer", reviewer_node)
    builder.add_node("verifier", verifier_node)

    # Add edges
    builder.set_entry_point("dispatch")
    builder.add_conditional_edges("dispatch", route_from_dispatch)
    builder.add_conditional_edges("planner", route_after_planner)
    builder.add_conditional_edges("coder", route_after_coder)
    builder.add_conditional_edges("reviewer", route_after_reviewer)
    builder.add_conditional_edges("verifier", route_after_verifier)

    return builder.compile()
