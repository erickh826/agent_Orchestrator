from langgraph.graph import StateGraph, END
from agents.state import OrchestratorState
from agents.nodes.planner import planner_node
from agents.nodes.coder import coder_node
from agents.nodes.reviewer import reviewer_node
from agents.nodes.verifier import verifier_node

def route_after_planner(state: OrchestratorState) -> str:
    # Example conditional edge logic
    if state.get("stage") == "blocked":
        return END
    return "coder"

def route_after_coder(state: OrchestratorState) -> str:
    if state.get("stage") == "failed":
        return END
    return "reviewer"

def route_after_reviewer(state: OrchestratorState) -> str:
    if state.get("stage") == "coding":  # returned to coder
        return "coder"
    return "verifier"

def route_after_verifier(state: OrchestratorState) -> str:
    if state.get("stage") == "coding":
        return "coder"
    elif state.get("stage") == "reviewing":
        return "reviewer"
    return END

def build_graph():
    builder = StateGraph(OrchestratorState)
    
    # Add nodes
    builder.add_node("planner", planner_node)
    builder.add_node("coder", coder_node)
    builder.add_node("reviewer", reviewer_node)
    builder.add_node("verifier", verifier_node)
    
    # Add edges
    builder.set_entry_point("planner")
    
    builder.add_conditional_edges("planner", route_after_planner)
    builder.add_conditional_edges("coder", route_after_coder)
    builder.add_conditional_edges("reviewer", route_after_reviewer)
    builder.add_conditional_edges("verifier", route_after_verifier)
    
    return builder.compile()
