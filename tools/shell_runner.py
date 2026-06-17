import subprocess
import os
from typing import Dict, Any, List

class ShellRunner:
    """
    Runner for shell commands inside the Product Repo.
    Includes guardrails, timeout, and output capturing (Section 18.2)
    """
    
    # Denylist to prevent destructive operations
    DENYLIST = [
        "rm -rf /", 
        "git clean -fdx",
        "git reset --hard", 
        "git push --force",
        "mkfs",
        "dd",
        "> /dev/sda"
    ]
    
    def __init__(self, product_repo_path: str, timeout_seconds: int = 60, max_output_size: int = 50000):
        self.product_repo_path = os.path.abspath(product_repo_path)
        self.timeout_seconds = timeout_seconds
        self.max_output_size = max_output_size
        
        if not os.path.exists(self.product_repo_path) or not os.path.isdir(self.product_repo_path):
            raise ValueError(f"Product repo path {self.product_repo_path} is invalid or does not exist.")

    def _is_allowed(self, command: str) -> bool:
        cmd_lower = command.lower()
        for denied in self.DENYLIST:
            if denied in cmd_lower:
                return False
        return True
        
    def _truncate_output(self, text: str) -> str:
        if not text:
            return ""
        if len(text) > self.max_output_size:
            return text[:self.max_output_size] + f"\n...[Truncated, exceeds {self.max_output_size} bytes]"
        return text

    def run(self, command: str) -> Dict[str, Any]:
        """
        Executes a shell command in the product repo CWD.
        """
        if not self._is_allowed(command):
            return {
                "command": command,
                "cwd": self.product_repo_path,
                "exit_code": -1,
                "stdout": "",
                "stderr": "Error: Command is present in the denylist and execution was blocked.",
                "blocked": True
            }
            
        try:
            # Use shell=True for convenience, but with strict CWD
            # Note: For Windows, we might want to specify powershell or use default cmd
            result = subprocess.run(
                command,
                shell=True,
                cwd=self.product_repo_path,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.timeout_seconds
            )
            
            return {
                "command": command,
                "cwd": self.product_repo_path,
                "exit_code": result.returncode,
                "stdout": self._truncate_output(result.stdout),
                "stderr": self._truncate_output(result.stderr),
                "blocked": False
            }
            
        except subprocess.TimeoutExpired as e:
            return {
                "command": command,
                "cwd": self.product_repo_path,
                "exit_code": -1,
                "stdout": self._truncate_output(e.stdout.decode('utf-8') if e.stdout else ""),
                "stderr": f"Error: Command timed out after {self.timeout_seconds} seconds.",
                "blocked": False
            }
        except Exception as e:
            return {
                "command": command,
                "cwd": self.product_repo_path,
                "exit_code": -1,
                "stdout": "",
                "stderr": f"Error: Execution failed with exception: {str(e)}",
                "blocked": False
            }
