import json
from agents.state import OrchestratorState
from adapters.product_repo_io import ProductRepoReader, ProductRepoWriter
from config.models import ModelFactory
from agents.nodes.common import ensure_attempts, now_iso, write_markdown


_SYSTEM_CODER = """You are an expert TypeScript/Node.js implementer.
You will be given a task spec and reference files. For each file listed under ## Owned Files (← create or ← update), output the complete file content.

Format your response as a JSON object:
{
  "files": [
    { "path": "relative/path/to/file.ts", "content": "...full file content..." }
  ],
  "summary": "brief description of what was implemented"
}

Rules:
- Output ONLY valid JSON. No markdown fences around the JSON.
- Use the exact relative paths from the task spec.
- Do NOT modify any file not listed in owned_files.
- Follow the auth pattern from TASK-008: requireApiKey + resolveAndAuth for [id] routes.
- Use .js extension on relative imports (e.g. '../lib/services.js').
- Return 201 on create, 200 on update, 204 on delete with no body.
- Return 422 for validation errors, 404 for not found."""


def _build_context(state: OrchestratorState) -> str:
    bundle = state.get("context_bundle") or {}
    parts = []
    task_spec = bundle.get("task_spec", "")
    if task_spec:
        parts.append(f"=== TASK SPEC ===\n{task_spec}")
    for path, content in bundle.items():
        if path == "task_spec":
            continue
        parts.append(f"=== {path} ===\n{content}")
    return "\n\n".join(parts)


def coder_node(state: OrchestratorState) -> dict:
    """
    Generate real code files for owned_files using the LLM and write them to the product repo.
    """
    task_id = state.get("task_id")
    print(f"[Coder] Implementing changes for {task_id}...")

    attempts = ensure_attempts(state)
    attempts["coder"] += 1

    reader = ProductRepoReader(state["product_repo_path"])
    writer = ProductRepoWriter(state["product_repo_path"])
    model_factory = ModelFactory(overrides=state.get("selected_models"))

    objective = state.get("objective", "Implement the task objective")
    acceptance = state.get("acceptance_criteria") or []
    owned_files = state.get("owned_files") or []
    prev_error = state.get("error_class") or ""

    context = _build_context(state)
    user_prompt = (
        f"Task: {task_id}\n"
        f"Objective: {objective}\n"
        f"Acceptance criteria:\n" + "\n".join(f"- {a}" for a in acceptance) +
        (f"\n\nPrevious verifier error (fix this):\n{prev_error}" if prev_error else "") +
        f"\n\n{context}"
    )

    raw_response = model_factory.generate_text(
        role="coder",
        system_prompt=_SYSTEM_CODER,
        user_prompt=user_prompt,
    )

    # Parse JSON response and write files
    touched_files: list[str] = []
    summary = raw_response
    write_errors: list[str] = []

    try:
        # Strip markdown fences if model wrapped the JSON anyway
        cleaned = raw_response.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            cleaned = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
        parsed = json.loads(cleaned)
        summary = parsed.get("summary", raw_response)
        for file_entry in parsed.get("files", []):
            path = file_entry.get("path", "").strip()
            content = file_entry.get("content", "")
            if not path or not content:
                continue
            try:
                writer.write_file(path, content)
                touched_files.append(path)
                print(f"  [Coder] Wrote {path}")
            except Exception as write_exc:
                write_errors.append(f"{path}: {write_exc}")
    except (json.JSONDecodeError, KeyError, TypeError) as parse_exc:
        write_errors.append(f"JSON parse failed: {parse_exc}")
        summary = raw_response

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
            str(summary),
            "",
            "## Touched Files",
            *([f"- {p}" for p in touched_files] or ["- (none written)"]),
            "",
            "## Write Errors",
            *([f"- {e}" for e in write_errors] or ["- none"]),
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
        "changed_files": touched_files or owned_files,
        "implementation_result_path": result_path,
        "evidence": (state.get("evidence") or []) + [
            f"Coder wrote {len(touched_files)} files",
            f"Coder report: {result_path}",
        ],
    }
