"""Model providers behind one small interface, so the provider is a config switch."""

from __future__ import annotations

from typing import Protocol

from .retriever import Hit


class LLM(Protocol):
    name: str

    def generate(self, system: str, user: str, hits: list[Hit]) -> str: ...


class BedrockLLM:
    name = "bedrock"

    def __init__(self, client, model_id: str, max_tokens: int = 700):
        self.client = client
        self.model_id = model_id
        self.max_tokens = max_tokens

    def generate(self, system: str, user: str, hits: list[Hit]) -> str:
        response = self.client.converse(
            modelId=self.model_id,
            system=[{"text": system}],
            messages=[{"role": "user", "content": [{"text": user}]}],
            inferenceConfig={"maxTokens": self.max_tokens, "temperature": 0},
        )
        return "".join(part.get("text", "") for part in response["output"]["message"]["content"])


class AnthropicLLM:
    name = "anthropic"

    def __init__(self, client, model: str, max_tokens: int = 700):
        self.client = client
        self.model = model
        self.max_tokens = max_tokens

    def generate(self, system: str, user: str, hits: list[Hit]) -> str:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(block.text for block in response.content if block.type == "text")


class OfflineLLM:
    """No model call: returns the best matching section verbatim. Useful for demos without credentials."""

    name = "offline"

    def generate(self, system: str, user: str, hits: list[Hit]) -> str:
        top = hits[0].chunk
        return f"From {top.title} > {top.section} [{top.source_id}]:\n\n{top.text}"
