from agents.state import OrchestratorState

def coder_node(state: OrchestratorState) -> dict:
    """
    Implements the code changes based on the plan.
    """
    print(f"[Coder] Implementing changes for {state.get('task_id')}...")
    
    attempts = state.get("attempts", {})
    attempts["coder"] = attempts.get("coder", 0) + 1
    
    # Update state
    return {
        "stage": "reviewing",
        "attempts": attempts,
        "changed_files": ["src/main.py"],
        "implementation_result_path": f"docs/agents/results/{state.get('task_id')}-agent.md"
    }
