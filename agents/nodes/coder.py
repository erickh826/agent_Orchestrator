from agents.state import OrchestratorState
from adapters.product_repo_io import ProductRepoWriter
from config.models import ModelFactory
from agents.nodes.common import ensure_attempts, now_iso, write_markdown


def coder_node(state: OrchestratorState) -> dict:
    """
    Produce implementation report for the task according to file-based contract.
    """
    task_id = state.get("task_id")
    print(f"[Coder] Implementing changes for {task_id}...")

    attempts = ensure_attempts(state)
    attempts["coder"] += 1

    writer = ProductRepoWriter(state["product_repo_path"])
    model_factory = ModelFactory(overrides=state.get("selected_models"))

    objective = state.get("objective", "Implement the task objective")
    acceptance = state.get("acceptance_criteria") or []
    owned_files = state.get("owned_files") or []
    touched_files = owned_files[:5]

    model_summary = model_factory.generate_text(
        role="coder",
        system_prompt="You are a coding implementer writing concise implementation summaries.",
        user_prompt=f"Task: {task_id}\nObjective: {objective}\nAcceptance: {acceptance}",
    )

    result_path = f"docs/agents/results/{task_id}-agent.md"
    result_md = "\n".join(
        [
            f"# {task_id} Implementation Report",
            "",
            f"- timestamp: {now_iso()}",
            f"- attempt: {attempts['coder']}",
            "",
            "## Objective",
            str(objective),
            "",
            "## Summary",
            model_summary,
            "",
            "## Touched Files",
            *([f"- {path}" for path in touched_files] or ["- (none listed in owned_files)"]),
            "",
            "## Acceptance Coverage",
            *([f"- {item}" for item in acceptance] or ["- (not specified)"]),
            "",
        ]
    )
    write_markdown(writer, result_path, result_md)

    return {
        "stage": "reviewing",
        "attempts": attempts,
        "changed_files": touched_files,
        "implementation_result_path": result_path,
        "evidence": (state.get("evidence") or []) + [f"Coder wrote {result_path}"],
    }
