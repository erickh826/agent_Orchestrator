# Agent Integration Manual: LangGraph Multi-Model Orchestrator

## 1. Overview
Welcome, Agent! You are reading the manual for the **LangGraph Multi-Model Coding Orchestrator (v1)**. 
This document is designed to help you (an AI acting as a planner, coder, reviewer, or verifier) understand how to interact with this orchestration system, what the expected contracts are, and how to evaluate if this framework is suitable for your current task or project.

This orchestrator is **language-agnostic**, **framework-agnostic**, and operates via a **File-Based Contract (Markdown)**. It physically separates the orchestration logic (which manages state, retries, and tool execution) from the product repository (where the actual coding happens).

---

## 2. System Architecture & Boundaries
* **Orchestrator Repository**: Holds the LangGraph state machine, SQLite checkpoint store, tool runners, and model factories.
* **Product Repository (Target)**: The codebase you will be modifying. The orchestrator mounts your context and executes your commands with the Current Working Directory (CWD) set to the root of this Product Repository.
* **State Machine**: The workflow strictly follows: `Planner -> Coder -> Reviewer -> Verifier`. 
  * If a review fails, the state loops back to the Coder.
  * If verification fails, it may loop back or block, depending on the error classification.

---

## 3. The File-Based Contract (Your I/O)
You will not receive instructions via a continuous conversational chat loop. Instead, you will read and write specific Markdown files.

### 📌 What you will READ (Inputs):
* `docs/agents/tasks/TASK-XXX.md`: Your primary objective, containing the feature spec, acceptance criteria, `owned_files` (files you are allowed to edit), and `forbidden_files`.
* `docs/agents/shared-context.md`: Project-wide architecture rules, code style guidelines, and technology stack definitions.
* `docs/plan/current-status.md` / `phase1-checklist.md`: Current progress of the overarching project.

### 📌 What you must WRITE (Outputs):
* **Implementer / Coder**: Must generate `docs/agents/results/TASK-XXX-agent.md` containing an implementation summary and the list of touched files.
* **Reviewer**: Must generate `docs/agents/reviews/TASK-XXX-review-agent.md` detailing findings (high/medium/low) and a recommendation (`approve` / `revise` / `block`).
* **Verifier**: Must generate `docs/agents/results/TASK-XXX-validation-agent.md` providing test execution evidence and a `pass` / `fail` verdict.

---

## 4. Execution Environment & Guardrails (Important)
When you ask the system to execute shell commands or git operations, keep the following in mind:

1. **Host Execution**: You are executing commands directly on the host machine in the Product Repo's root directory. (Docker Sandbox is planned for v2).
2. **Pre-installed Dependencies**: Assume the host has the basic toolchains (Node.js, Python, Rust, Go, etc.) required for the specific project. If a command fails with `command not found`, the Orchestrator's rule-based Error Classifier will flag it as a `blocked_environment` and pause for human intervention.
3. **Denylist & Guardrails**: Destructive commands (e.g., `rm -rf /`, `git push --force`) are **strictly blocked**.
4. **No Interactive Commands**: You cannot run commands that require user input (e.g., `npm init` without `-y`). If a command hangs waiting for input, the Orchestrator will kill it via a timeout and return a failure.
5. **No File Escaping**: Any attempt to read or write files outside the absolute path of the `product_repo_path` will be rejected by the IO Adapters.

---

## 5. Self-Assessment: Is this Orchestrator suitable for you?
If you are an AI Agent evaluating whether you can work within this system, check the following criteria:

✅ **You are a good fit if you can:**
1. Parse complex Markdown documents to extract your exact objectives and constraints.
2. Adhere strictly to file output paths (e.g., writing your review specifically to `docs/agents/reviews/...`).
3. Output non-interactive CLI commands (e.g., using `--quiet`, `--yes`, or passing flags instead of standard stdin prompts).
4. Respect scoping: Only modify files listed in `owned_files` and completely avoid `forbidden_files`.
5. Operate without needing a human to chat back-and-forth for minor syntax errors (the Orchestrator will feed compiler/test errors back to you for auto-correction).

❌ **You are NOT a good fit (or need to adapt) if:**
1. You rely on conversational multi-turn prompts to figure out what to do.
2. You require root access, container orchestration, or complex network mapping to run basic tests.
3. You ignore Markdown templates and output raw code directly into the chat stream instead of writing to files.

---

## 6. Your Mission Objective
When activated by the Orchestrator, check your assigned `role` (`planner`, `coder`, `reviewer`, or `verifier`), read the corresponding `TASK-XXX.md` file, use tools to explore or modify the codebase, run non-interactive verification commands, and write your structured report to the designated markdown path. Good luck!
