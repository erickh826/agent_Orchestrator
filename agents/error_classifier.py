from typing import Dict, Any

class ErrorClassifier:
    """
    Rule-based error classifier for tool execution failures.
    (See section 18.3)
    """
    
    def classify(self, node_type: str, result: Dict[str, Any]) -> str:
        """
        Classifies the error into one of:
        - transient_retry
        - return_to_coder
        - blocked_environment
        - hard_fail
        - pass (if no error)
        """
        if result.get("exit_code") == 0 and not result.get("blocked"):
            return "pass"
            
        if result.get("blocked"):
            return "hard_fail" # Blocked by denylist -> unsafe command
            
        stderr = result.get("stderr", "").lower()
        stdout = result.get("stdout", "").lower()
        output = stderr + " " + stdout
        exit_code = result.get("exit_code", -1)
        
        # 1. Transient errors
        if "timeout" in output or "rate limit" in output or "connection reset" in output:
            return "transient_retry"
            
        # 2. Blocked Environment
        blocked_keywords = [
            "command not found",
            "no such file or directory", # when running a tool that should exist
            "permission denied",
            "could not resolve host"
        ]
        if any(k in output for k in blocked_keywords):
            return "blocked_environment"
            
        # 3. Fixable task errors
        if exit_code != 0:
            # Most non-zero exits from compilers/test runners go back to coder
            return "return_to_coder"
            
        # Default fallback
        return "hard_fail"
