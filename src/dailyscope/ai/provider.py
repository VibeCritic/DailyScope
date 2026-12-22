"""Multi-LLM provider abstraction — OpenAI, Anthropic, Google Gemini, Ollama."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from ..config import AIConfig


@dataclass
class CompletionResult:
    text: str
    model: str
    usage: dict


class AIProvider(ABC):
    @abstractmethod
    def complete(self, prompt: str, system: str = "") -> CompletionResult:
        ...


class OpenAIProvider(AIProvider):
    def __init__(self, config: AIConfig):
        try:
            import openai
        except ImportError:
            raise ImportError("Install openai: pip install 'dailyscope[openai]'")
        self.client = openai.OpenAI(api_key=config.api_key, base_url=config.base_url or None)
        self.model = config.model or "gpt-4o-mini"
        self.config = config

    def complete(self, prompt: str, system: str = "") -> CompletionResult:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
        )
        choice = resp.choices[0]
        return CompletionResult(
            text=choice.message.content or "",
            model=resp.model,
            usage={
                "prompt_tokens": resp.usage.prompt_tokens,
                "completion_tokens": resp.usage.completion_tokens,
            },
        )


class AnthropicProvider(AIProvider):
    def __init__(self, config: AIConfig):
        try:
            import anthropic
        except ImportError:
            raise ImportError("Install anthropic: pip install 'dailyscope[anthropic]'")
        self.client = anthropic.Anthropic(api_key=config.api_key)
        self.model = config.model or "claude-haiku-3-5-20241022"
        self.config = config

    def complete(self, prompt: str, system: str = "") -> CompletionResult:
        kwargs = {
            "model": self.model,
            "max_tokens": self.config.max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            kwargs["system"] = system
        resp = self.client.messages.create(**kwargs)
        text = resp.content[0].text if resp.content else ""
        return CompletionResult(
            text=text,
            model=resp.model,
            usage={
                "input_tokens": resp.usage.input_tokens,
                "output_tokens": resp.usage.output_tokens,
            },
        )


class GeminiProvider(AIProvider):
    def __init__(self, config: AIConfig):
        try:
            import google.generativeai as genai
        except ImportError:
            raise ImportError("Install google-generativeai: pip install 'dailyscope[google]'")
        genai.configure(api_key=config.api_key)
        self.model = genai.GenerativeModel(config.model or "gemini-2.0-flash")
        self.config = config

    def complete(self, prompt: str, system: str = "") -> CompletionResult:
        full_prompt = f"{system}\n\n{prompt}" if system else prompt
        resp = self.model.generate_content(full_prompt)
        return CompletionResult(
            text=resp.text or "",
            model=self.config.model or "gemini-2.0-flash",
            usage={},
        )


class OllamaProvider(AIProvider):
    def __init__(self, config: AIConfig):
        import requests
        self.base_url = config.base_url or "http://localhost:11434"
        self.model = config.model or "llama3.2"
        self.config = config
        self._requests = requests

    def complete(self, prompt: str, system: str = "") -> CompletionResult:
        resp = self._requests.post(
            f"{self.base_url}/api/generate",
            json={
                "model": self.model,
                "prompt": prompt,
                "system": system,
                "stream": False,
                "options": {"temperature": self.config.temperature},
            },
            timeout=120,
        )
        resp.raise_for_status()
        data = resp.json()
        return CompletionResult(
            text=data.get("response", ""),
            model=self.model,
            usage={"eval_count": data.get("eval_count", 0)},
        )


class NoAIProvider(AIProvider):
    """Fallback when no AI provider is configured — returns keyword-based summary."""

    def __init__(self, config: AIConfig | None = None):
        pass

    def complete(self, prompt: str, system: str = "") -> CompletionResult:
        return CompletionResult(text="", model="none", usage={})


def create_provider(config: AIConfig) -> AIProvider:
    providers = {
        "openai": OpenAIProvider,
        "anthropic": AnthropicProvider,
        "gemini": GeminiProvider,
        "google": GeminiProvider,
        "ollama": OllamaProvider,
        "none": NoAIProvider,
    }
    cls = providers.get(config.provider.lower(), NoAIProvider)
    return cls(config)
