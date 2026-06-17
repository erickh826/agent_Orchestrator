from agents.state import OrchestratorState
from adapters.product_repo_io import ProductRepoReader
from agents.nodes.common import parse_task_markdown, read_text


def planner_node(state: OrchestratorState) -> dict:
    """
    Analyze TASK markdown and prepare execution context for downstream nodes.
    """
    print("[Planner] Analyzing task...")

    task_id = state.get("task_id", "TASK-UNKNOWN")
    reader = ProductRepoReader(state["product_repo_path"])

    task_path = f"docs/agents/tasks/{task_id}.md"
    shared_context_path = "docs/agents/shared-context.md"
    status_path = "docs/plan/current-status.md"
    checklist_path = "docs/plan/phase1-checklist.md"

    task_md = read_text(reader, task_path)
    parsed = parse_task_markdown(task_md)

    inputs = [task_path, shared_context_path, status_path, checklist_path]

    return {
        "stage": "coding",
        "objective": parsed["objective"],
        "owned_files": parsed["owned_files"],
        "forbidden_files": parsed["forbidden_files"],
        "acceptance_criteria": parsed["acceptance_criteria"],
        "validation_steps": parsed["validation_steps"],
        "inputs": inputs,
        "evidence": [f"Planner parsed {task_path}"],
    }
