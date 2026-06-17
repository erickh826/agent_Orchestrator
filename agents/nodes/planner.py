from agents.state import OrchestratorState
from adapters.product_repo_io import ProductRepoReader
from agents.nodes.common import parse_task_markdown, read_text


# Extra reference files the Coder needs as context regardless of task
_ALWAYS_LOAD = [
    "docs/agents/shared-context.md",
    "docs/plan/current-status.md",
]

# Per-task extra context files extracted from "## Inputs" section of TASK markdown
def _extract_inputs(task_md: str) -> list[str]:
    lines = task_md.splitlines()
    result = []
    in_inputs = False
    for line in lines:
        stripped = line.strip()
        if stripped.lower().startswith("## inputs"):
            in_inputs = True
            continue
        if in_inputs and stripped.startswith("#"):
            break
        if in_inputs and (stripped.startswith("-") or stripped.startswith("*")):
            path = stripped[1:].strip()
            # strip markdown inline code
            path = path.strip("`").strip()
            if path:
                result.append(path)
    return result


def planner_node(state: OrchestratorState) -> dict:
    """
    Analyze TASK markdown and load full context (task spec + reference files) into state.
    """
    print("[Planner] Analyzing task...")

    task_id = state.get("task_id", "TASK-UNKNOWN")
    reader = ProductRepoReader(state["product_repo_path"])

    task_path = f"docs/agents/tasks/{task_id}.md"
    task_md = read_text(reader, task_path) or ""
    parsed = parse_task_markdown(task_md)

    # Collect all reference files to load
    declared_inputs = _extract_inputs(task_md)
    all_input_paths = list(dict.fromkeys(_ALWAYS_LOAD + declared_inputs))

    # Load file contents into a context bundle for the Coder
    context_bundle: dict[str, str] = {"task_spec": task_md}
    for path in all_input_paths:
        content = read_text(reader, path)
        if content:
            context_bundle[path] = content

    return {
        "stage": "coding",
        "objective": parsed["objective"],
        "owned_files": parsed["owned_files"],
        "forbidden_files": parsed["forbidden_files"],
        "acceptance_criteria": parsed["acceptance_criteria"],
        "validation_steps": parsed["validation_steps"],
        "inputs": all_input_paths,
        "context_bundle": context_bundle,
        "evidence": [f"Planner parsed {task_path}, loaded {len(context_bundle)} context files"],
    }
