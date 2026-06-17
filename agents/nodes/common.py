import os
import re
from datetime import datetime
from typing import Dict, List

from adapters.product_repo_io import ProductRepoReader, ProductRepoWriter


def now_iso() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def read_text(reader: ProductRepoReader, path: str) -> str:
    return reader.read_file(path) or ""


def parse_task_markdown(task_markdown: str) -> Dict[str, List[str] | str]:
    lines = task_markdown.splitlines()

    title = ""
    for line in lines:
        if line.strip().startswith("#"):
            title = line.strip().lstrip("#").strip()
            break

    def _list_after(header_pattern: str) -> List[str]:
        out: List[str] = []
        in_section = False
        for raw in lines:
            line = raw.strip()
            if re.match(header_pattern, line, flags=re.IGNORECASE):
                in_section = True
                continue
            if in_section and line.startswith("#"):
                break
            if in_section and (line.startswith("-") or line.startswith("*")):
                out.append(line[1:].strip())
        return out

    owned = _list_after(r"^#{1,6}\s*owned_files")
    forbidden = _list_after(r"^#{1,6}\s*forbidden_files")
    acceptance = _list_after(r"^#{1,6}\s*acceptance")
    validation = _list_after(r"^#{1,6}\s*validation")

    objective = title or "Task objective from TASK markdown"
    return {
        "objective": objective,
        "owned_files": owned,
        "forbidden_files": forbidden,
        "acceptance_criteria": acceptance,
        "validation_steps": validation,
    }


def write_markdown(writer: ProductRepoWriter, path: str, content: str) -> str:
    writer.write_file(path, content)
    return path


def ensure_attempts(state: dict) -> Dict[str, int]:
    attempts = state.get("attempts") or {}
    return {
        "coder": int(attempts.get("coder", 0)),
        "reviewer": int(attempts.get("reviewer", 0)),
        "verifier": int(attempts.get("verifier", 0)),
    }


def orchestrator_root() -> str:
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
