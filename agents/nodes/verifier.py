from agents.state import OrchestratorState
from adapters.product_repo_io import ProductRepoWriter
from agents.error_classifier import ErrorClassifier
from tools.shell_runner import ShellRunner
from agents.nodes.common import ensure_attempts, now_iso, write_markdown


def verifier_node(state: OrchestratorState) -> dict:
    """
    Execute non-interactive validation command and classify the result.
    """
    print("[Verifier] Running validation tests...")

    attempts = ensure_attempts(state)
    attempts["verifier"] += 1
    max_retries = int(state.get("max_retries", 2))
    task_id = state.get("task_id")

    command = state.get("validation_command") or "npm run typecheck:server"
    runner = ShellRunner(product_repo_path=state["product_repo_path"], timeout_seconds=120)
    result = runner.run(command)

    classifier = ErrorClassifier()
    error_class = classifier.classify("verifier", result)

    stage = "done"
    final_verdict = "pass"
    next_step = "Completed"

    if error_class == "transient_retry" and attempts["verifier"] <= max_retries:
        stage = "verifying"
        final_verdict = "fail"
        next_step = "Retry verifier due to transient error"
    elif error_class == "return_to_coder":
        stage = "coding"
        final_verdict = "fail"
        next_step = "Return to coder to fix validation failures"
    elif error_class == "blocked_environment":
        stage = "blocked"
        final_verdict = "blocked"
        next_step = "Environment intervention required"
    elif error_class == "hard_fail":
        stage = "failed"
        final_verdict = "fail"
        next_step = "Hard failure requires intervention"

    writer = ProductRepoWriter(state["product_repo_path"])
    validation_path = f"docs/agents/results/{task_id}-validation-agent.md"
    validation_md = "\n".join(
        [
            f"# {task_id} Validation Report",
            "",
            f"- timestamp: {now_iso()}",
            f"- attempt: {attempts['verifier']}",
            f"- command: {command}",
            f"- exit_code: {result.get('exit_code')}",
            f"- error_class: {error_class}",
            f"- verdict: {final_verdict}",
            "",
            "## Stdout",
            "```text",
            str(result.get("stdout", "")),
            "```",
            "",
            "## Stderr",
            "```text",
            str(result.get("stderr", "")),
            "```",
            "",
        ]
    )
    write_markdown(writer, validation_path, validation_md)

    return {
        "stage": stage,
        "attempts": attempts,
        "validation_result_path": validation_path,
        "final_verdict": final_verdict,
        "error_class": error_class,
        "next_step": next_step,
        "tool_logs": (state.get("tool_logs") or []) + [result],
        "evidence": (state.get("evidence") or []) + [f"Verifier wrote {validation_path}"],
    }
