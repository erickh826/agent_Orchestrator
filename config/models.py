import os
from typing import Optional


def _safe_import(path: str):
    try:
        module_name, symbol = path.rsplit(".", 1)
        module = __import__(module_name, fromlist=[symbol])
        return getattr(module, symbol)
    except Exception:
        return None


class ModelFactory:
    """
    Factory to instantiate LLMs based on role and fallback rules.
    """

    DEFAULT_MAPPING = {
        "planner": "claude",
        "coder": "claude",
        "reviewer": "gemini",
        "verifier": "openai",
    }

    def __init__(self, overrides: Optional[dict] = None):
        self.mapping = self.DEFAULT_MAPPING.copy()
        if overrides:
            self.mapping.update(overrides)

    def _provider_for_role(self, role: str) -> str:
        provider = self.mapping.get(role, "openai").lower()
        aliases = {
            "anthropic": "claude",
            "google": "gemini",
            "gpt": "openai",
        }
        return aliases.get(provider, provider)

    def _build_model(self, provider: str):
        if provider == "claude":
            chat_cls = _safe_import("langchain_anthropic.ChatAnthropic")
            if chat_cls and os.getenv("ANTHROPIC_API_KEY"):
                return chat_cls(model="claude-3-5-sonnet-20240620", temperature=0)
            return None

        if provider == "gemini":
            chat_cls = _safe_import("langchain_google_genai.ChatGoogleGenerativeAI")
            if chat_cls and os.getenv("GOOGLE_API_KEY"):
                return chat_cls(model="gemini-1.5-pro", temperature=0)
            return None

        chat_cls = _safe_import("langchain_openai.ChatOpenAI")
        if chat_cls and os.getenv("OPENAI_API_KEY"):
            return chat_cls(model="gpt-4o", temperature=0)
        return None

    def get_model(self, role: str):
        provider = self._provider_for_role(role)
        model = self._build_model(provider)
        if model is not None:
            return model

        for fallback in ("openai", "claude", "gemini"):
            model = self._build_model(fallback)
            if model is not None:
                return model
        return None

    def generate_text(self, role: str, system_prompt: str, user_prompt: str) -> str:
        model = self.get_model(role)
        if model is None:
            return (
                f"[Mock-{role}] No provider key found. "
                "Generated deterministic placeholder content for orchestration flow.\n\n"
                f"System: {system_prompt[:240]}\n"
                f"User: {user_prompt[:480]}"
            )

        try:
            result = model.invoke(
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ]
            )
            content = getattr(result, "content", "")
            return content if isinstance(content, str) else str(content)
        except Exception as exc:
            return f"[Mock-{role}] Model invocation failed: {exc}"

    def get_mapping(self) -> dict:
        return self.mapping.copy()
