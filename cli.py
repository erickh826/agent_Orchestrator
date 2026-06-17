import typer
from typing import Optional
from agents.state import OrchestratorState
from checkpoints.sqlite_store import SQLiteStore
from config.settings import load_runtime_config
from config.models import ModelFactory
import uuid
import json
import os
from dotenv import load_dotenv


ORCHESTRATOR_ROOT = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(ORCHESTRATOR_ROOT, ".env"))

app = typer.Typer(help="LangGraph Multi-Model Coding Orchestrator CLI")

store = SQLiteStore()

@app.command()
def run_task(
    task_id: str = typer.Argument(..., help="The ID of the task (e.g., TASK-009)"),
    product_repo_path: str = typer.Argument(..., help="Absolute path to the target product repository"),
    mode: str = typer.Option("full", help="implement, review, verify, or full"),
    model_overrides: Optional[str] = typer.Option(None, help="JSON string for model overrides"),
    max_retries: int = typer.Option(2, help="Max retries for coding/verification"),
    validation_command: Optional[str] = typer.Option(None, help="Validation command for verifier node"),
    dry_run: bool = typer.Option(False, help="Print plan but do not execute")
):
    """
    Start a new orchestrator run for a given task.
    """
    run_id = f"run-{uuid.uuid4().hex[:8]}"
    repo_abs = os.path.abspath(product_repo_path)
    runtime = load_runtime_config(ORCHESTRATOR_ROOT)
    configured_models = runtime.get("models", {})
    configured_policy = runtime.get("policy", {})
    
    typer.echo(f"Starting run {run_id} for task {task_id} in repo {repo_abs}")
    
    # Initialize basic state
    initial_state: OrchestratorState = {
        "run_id": run_id,
        "task_id": task_id,
        "role": "orchestrator",
        "mode": mode,
        "stage": "planning",
        "product_repo_path": repo_abs,
        "orchestrator_version": "v1.0.0",
        "max_retries": max_retries if max_retries >= 0 else int(configured_policy.get("max_retries", 2)),
        "validation_command": validation_command or str(configured_policy.get("validation_command", "npm run typecheck:server")),
        "attempts": {
            "coder": 0,
            "reviewer": 0,
            "verifier": 0
        },
        "selected_models": configured_models,
    }

    mode_to_stage = {
        "full": "planning",
        "implement": "coding",
        "review": "reviewing",
        "verify": "verifying",
    }
    initial_state["stage"] = mode_to_stage.get(mode.lower(), "planning")

    if model_overrides:
        override_dict = json.loads(model_overrides)
        merged = dict(initial_state.get("selected_models") or {})
        merged.update(override_dict)
        initial_state["selected_models"] = merged

    store.save_run_state(run_id, initial_state)
    store.append_event(run_id, {"type": "RUN_STARTED", "task_id": task_id, "mode": mode})

    if dry_run:
        typer.echo(f"[Dry Run] Initial state saved: {json.dumps(initial_state, indent=2)}")
        return

    # invoke LangGraph graph here
    from agents.graph import build_graph
    graph = build_graph()
    typer.echo("Executing LangGraph workflow...")
    
    final_state = graph.invoke(initial_state)
    
    # Save the final state back to DB
    store.save_run_state(run_id, final_state)
    store.append_event(run_id, {"type": "RUN_COMPLETED", "final_verdict": final_state.get("final_verdict", "unknown")})
    
    typer.echo(f"Run completed. Final stage: {final_state.get('stage')}, Verdict: {final_state.get('final_verdict')}")


@app.command()
def resume_run(
    run_id: str = typer.Argument(..., help="The ID of the run to resume"),
):
    """
    Resume an orchestrator run from a checkpoint.
    """
    state = store.load_run_state(run_id)
    if not state:
        typer.echo(f"Error: Run {run_id} not found in checkpoint store.", err=True)
        raise typer.Exit(1)

    typer.echo(f"Resuming run {run_id} from stage: {state.get('stage')}")

    from agents.graph import build_graph
    graph = build_graph()
    final_state = graph.invoke(state)

    store.save_run_state(run_id, final_state)
    store.append_event(run_id, {"type": "RUN_RESUMED", "final_stage": final_state.get("stage")})
    typer.echo(f"Resume completed. Final stage: {final_state.get('stage')}, Verdict: {final_state.get('final_verdict')}")

@app.command()
def inspect_run(
    run_id: str = typer.Argument(..., help="The ID of the run to inspect"),
):
    """
    Display node history, failure reasons, and output paths of a run.
    """
    state = store.load_run_state(run_id)
    if not state:
        typer.echo(f"Error: Run {run_id} not found.", err=True)
        raise typer.Exit(1)
        
    typer.echo(json.dumps(state, indent=2))


@app.command()
def diagnose_providers(
    dry_run: bool = typer.Option(True, help="Only report provider availability without invoking models"),
):
    """
    Check which providers are available in the current environment and optionally invoke each one.
    """
    provider_env = {
        "openai": bool(os.getenv("OPENAI_API_KEY")),
        "claude": bool(os.getenv("ANTHROPIC_API_KEY")),
        "gemini": bool(os.getenv("GOOGLE_API_KEY")),
        "openrouter": bool(os.getenv("OPENROUTER_API_KEY")),
        "deepseek": bool(os.getenv("DEEPSEEK_API_KEY")),
    }

    typer.echo(json.dumps({"provider_env": provider_env}, indent=2))

    if dry_run:
        return

    factory = ModelFactory(overrides={
        "planner": "openai",
        "coder": "claude",
        "reviewer": "gemini",
        "verifier": "openrouter",
    })

    probes = {
        "openai": factory._build_model("openai"),
        "claude": factory._build_model("claude"),
        "gemini": factory._build_model("gemini"),
        "openrouter": factory._build_model("openrouter"),
    }

    results = {}
    for provider_name, model in probes.items():
        if model is None:
            results[provider_name] = {"available": False, "response": None}
            continue

        try:
            response = model.invoke([
                {"role": "system", "content": "Reply with exactly: OK"},
                {"role": "user", "content": "ping"},
            ])
            results[provider_name] = {
                "available": True,
                "response_preview": str(getattr(response, "content", response))[:80],
            }
        except Exception as exc:
            results[provider_name] = {
                "available": True,
                "error": str(exc),
            }

    typer.echo(json.dumps({"probe_results": results}, indent=2))


if __name__ == "__main__":
    app()
