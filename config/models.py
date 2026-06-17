import os
from typing import Optional
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.language_models.chat_models import BaseChatModel

class ModelFactory:
    """
    Factory to instantiate LLMs based on role and fallback rules.
    Provides structured output wrappers and telemetry hooks.
    (See section 18.4)
    """
    
    DEFAULT_MAPPING = {
        "planner": "claude",
        "coder": "claude",
        "reviewer": "gemini",
        "verifier": "openai" # fallback/tool execution
    }

    def __init__(self, overrides: Optional[dict] = None):
        self.mapping = self.DEFAULT_MAPPING.copy()
        if overrides:
            self.mapping.update(overrides)
            
    def get_model(self, role: str) -> BaseChatModel:
        provider = self.mapping.get(role, "openai").lower()
        
        # In a real implementation, we would handle retry/backoff policies here
        # or use LangChain's built-in retry mechanisms.
        
        if provider == "claude":
            # Requires ANTHROPIC_API_KEY
            return ChatAnthropic(model="claude-3-5-sonnet-20240620", temperature=0)
            
        elif provider == "gemini":
            # Requires GOOGLE_API_KEY
            return ChatGoogleGenerativeAI(model="gemini-1.5-pro", temperature=0)
            
        elif provider == "openai":
            # Requires OPENAI_API_KEY
            return ChatOpenAI(model="gpt-4o", temperature=0)
            
        else:
            # Fallback to OpenAI as generic
            return ChatOpenAI(model="gpt-4o", temperature=0)
