from agents.state import OrchestratorState

def reviewer_node(state: OrchestratorState) -> dict:
    """
    Reviews the code changes.
    """
    print(f"[Reviewer] Reviewing changes...")
    
    attempts = state.get("attempts", {})
    attempts["reviewer"] = attempts.get("reviewer", 0) + 1
    
    # In reality, review could result in 'revise' causing conditional routing.
    return {
        "stage": "verifying",
        "attempts": attempts,
        "review_result_path": f"docs/agents/reviews/{state.get('task_id')}-review-agent.md"
    }
