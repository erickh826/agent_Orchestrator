import json
import os
from typing import Any, Dict


def _read_json(path: str) -> Dict[str, Any]:
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)
    return data if isinstance(data, dict) else {}


def load_runtime_config(root_path: str) -> Dict[str, Any]:
    models_path = os.path.join(root_path, "config", "models.json")
    policy_path = os.path.join(root_path, "config", "policy.json")

    model_config = _read_json(models_path)
    policy_config = _read_json(policy_path)

    return {
        "models": model_config,
        "policy": {
            "max_retries": int(policy_config.get("max_retries", 2)),
            "validation_command": str(policy_config.get("validation_command", "npm run typecheck:server")),
        },
    }
