from agents.state import OrchestratorState

def planner_node(state: OrchestratorState) -> dict:
    """
    Analyzes the task, extracts objectives and file scopes.
    """
    print("[Planner] Analyzing task...")
    
    # In a real implementation, call Claude here via ModelFactory
    # Update state
    return {
        "stage": "coding",
        "objective": "Implemented objective based on task.",
        "owned_files": ["src/main.py"],
        "forbidden_files": []
    }
