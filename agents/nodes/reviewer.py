from agents.state import OrchestratorState
from adapters.product_repo_io import ProductRepoReader, ProductRepoWriter
from config.models import ModelFactory
from agents.nodes.common import ensure_attempts, now_iso, write_markdown


def reviewer_node(state: OrchestratorState) -> dict:
    """
    Review implementation report and decide whether to approve or request revision.
    """
    print("[Reviewer] Reviewing changes...")

    attempts = ensure_attempts(state)
    attempts["reviewer"] += 1
    max_retries = int(state.get("max_retries", 2))

    task_id = state.get("task_id")
    impl_path = state.get("implementation_result_path") or f"docs/agents/results/{task_id}-agent.md"

    reader = ProductRepoReader(state["product_repo_path"])
    writer = ProductRepoWriter(state["product_repo_path"])
    model_factory = ModelFactory(overrides=state.get("selected_models"))

    implementation_md = reader.read_file(impl_path) or ""

    findings = []
    if "## Touched Files" not in implementation_md:
        findings.append("Missing Touched Files section")
    if "## Acceptance Coverage" not in implementation_md:
        findings.append("Missing Acceptance Coverage section")

    recommendation = "approve" if not findings else "revise"
    next_stage = "verifying"
    final_verdict = state.get("final_verdict")
    next_step = "Proceed to verifier"

    if recommendation == "revise":
        if attempts["reviewer"] <= max_retries:
            next_stage = "coding"
            next_step = "Return to coder with findings"
        else:
            next_stage = "blocked"
            final_verdict = "blocked"
            recommendation = "block"
            next_step = "Max review retries exceeded"

    review_summary = model_factory.generate_text(
        role="reviewer",
        system_prompt="You are a strict code reviewer. Summarize findings briefly.",
        user_prompt=f"Task: {task_id}\nFindings: {findings or ['none']}\nRecommendation: {recommendation}",
    )

    review_path = f"docs/agents/reviews/{task_id}-review-agent.md"
    review_md = "\n".join(
        [
            f"# {task_id} Review Report",
            "",
            f"- timestamp: {now_iso()}",
            f"- attempt: {attempts['reviewer']}",
            f"- recommendation: {recommendation}",
            "",
            "## Findings",
            *([f"- {item}" for item in findings] or ["- no blocking findings"]),
            "",
            "## Reviewer Summary",
            review_summary,
            "",
        ]
    )
    write_markdown(writer, review_path, review_md)

    return {
        "stage": next_stage,
        "attempts": attempts,
        "review_result_path": review_path,
        "review_recommendation": recommendation,
        "final_verdict": final_verdict,
        "next_step": next_step,
        "evidence": (state.get("evidence") or []) + [f"Reviewer wrote {review_path}"],
    }
