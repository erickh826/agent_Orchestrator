import typer
from typing import Optional
from agents.state import OrchestratorState
from checkpoints.sqlite_store import SQLiteStore
import uuid
import json

app = typer.Typer(help="LangGraph Multi-Model Coding Orchestrator CLI")

store = SQLiteStore()

@app.command()
def run_task(
    task_id: str = typer.Argument(..., help="The ID of the task (e.g., TASK-009)"),
    product_repo_path: str = typer.Argument(..., help="Absolute path to the target product repository"),
    mode: str = typer.Option("full", help="implement, review, verify, or full"),
    model_overrides: Optional[str] = typer.Option(None, help="JSON string for model overrides"),
    max_retries: int = typer.Option(2, help="Max retries for coding/verification"),
    dry_run: bool = typer.Option(False, help="Print plan but do not execute")
):
    """
    Start a new orchestrator run for a given task.
    """
    run_id = f"run-{uuid.uuid4().hex[:8]}"
    
    typer.echo(f"Starting run {run_id} for task {task_id} in repo {product_repo_path}")
    
    # Initialize basic state
    initial_state: OrchestratorState = {
        "run_id": run_id,
        "task_id": task_id,
        "role": "orchestrator",
        "stage": "planning",
        "product_repo_path": product_repo_path,
        "orchestrator_version": "v1.0.0",
        "attempts": {
            "coder": 0,
            "reviewer": 0,
            "verifier": 0
        }
    }
    
    if model_overrides:
        initial_state["selected_models"] = json.loads(model_overrides)
        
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
    # TODO: resume LangGraph graph here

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


if __name__ == "__main__":
    app()
