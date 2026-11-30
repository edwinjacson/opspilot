"""Settings, read from environment variables so the same image runs locally and on AWS."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _env(name: str, default: str) -> str:
    return os.environ.get(name, default)


@dataclass(frozen=True)
class Settings:
    # Where the markdown runbooks live (a folder baked into the image, or synced from S3).
    runbooks_dir: Path = field(default_factory=lambda: Path(_env("OPSPILOT_RUNBOOKS_DIR", "runbooks")))

    # "tfidf" runs anywhere with no cloud access; "bedrock" uses Titan embeddings.
    retriever: str = field(default_factory=lambda: _env("OPSPILOT_RETRIEVER", "tfidf"))

    # "bedrock", "anthropic" or "offline" (returns the best matching runbook section, no model call).
    llm_provider: str = field(default_factory=lambda: _env("OPSPILOT_LLM", "offline"))

    aws_region: str = field(default_factory=lambda: _env("AWS_REGION", "eu-west-2"))
    bedrock_model_id: str = field(
        # EU geo inference profile — Sonnet 4.5 has no on-demand ID in eu-west-2.
        default_factory=lambda: _env("OPSPILOT_BEDROCK_MODEL", "eu.anthropic.claude-sonnet-4-5-20250929-v1:0")
    )
    bedrock_embed_model_id: str = field(
        default_factory=lambda: _env("OPSPILOT_BEDROCK_EMBED_MODEL", "amazon.titan-embed-text-v2:0")
    )
    anthropic_model: str = field(default_factory=lambda: _env("OPSPILOT_ANTHROPIC_MODEL", "claude-sonnet-4-5"))

    top_k: int = field(default_factory=lambda: int(_env("OPSPILOT_TOP_K", "4")))
    # Below this retrieval score the assistant says the runbooks don't cover the question,
    # rather than letting the model guess.
    min_score: float = field(default_factory=lambda: float(_env("OPSPILOT_MIN_SCORE", "0.18")))
