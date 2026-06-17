from typing import TypedDict, Optional, List, Dict, Any
from typing_extensions import NotRequired

class OrchestratorState(TypedDict):
    """
    State model for the LangGraph orchestrator.
    Defined in Section 5 of system_spec.md
    """
    
    # 基本欄位
    run_id: str
    task_id: str
    role: str
    stage: str # planning/coding/reviewing/verifying/done/failed/blocked
    product_repo_path: str
    orchestrator_version: str
    mode: NotRequired[str] # implement/review/verify/full
    
    # Task Context
    objective: NotRequired[str]
    owned_files: NotRequired[List[str]]
    forbidden_files: NotRequired[List[str]]
    inputs: NotRequired[List[str]] # e.g. path to shared-context
    acceptance_criteria: NotRequired[List[str]]
    validation_steps: NotRequired[List[str]]
    
    # Execution Context
    selected_models: NotRequired[Dict[str, str]] # planner/coder/reviewer/verifier
    attempts: NotRequired[Dict[str, int]] # coder/reviewer/verifier attempts
    max_retries: NotRequired[int]
    validation_command: NotRequired[str]
    context_bundle: NotRequired[Dict[str, str]] # path -> file content loaded by planner
    tool_logs: NotRequired[List[Dict[str, Any]]] # cmd, cwd, exit_code, stdout, stderr summary
    changed_files: NotRequired[List[str]]
    evidence: NotRequired[List[str]]
    
    # Outputs
    implementation_result_path: NotRequired[str]
    review_result_path: NotRequired[str]
    review_recommendation: NotRequired[str] # approve/revise/block
    validation_result_path: NotRequired[str]
    final_verdict: NotRequired[str] # pass/fail/blocked
    next_step: NotRequired[str]
    error_class: NotRequired[str] # for error classifier feedback
