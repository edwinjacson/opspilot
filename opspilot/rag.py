"""Retrieve, decide whether the runbooks cover the question, then answer with citations."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .config import Settings
from .ingest import load_runbooks
from .llm import LLM, AnthropicLLM, BedrockLLM, OfflineLLM
from .retriever import BedrockEmbeddingRetriever, Hit, Retriever, TfidfRetriever

SYSTEM_PROMPT = """You are OpsPilot, an assistant for platform and DevOps engineers.
Answer ONLY from the runbook excerpts provided. Each excerpt starts with a source id in square brackets.
Rules:
- Give the steps in order, with the exact commands from the runbook.
- Cite the source id in square brackets after each step or fact you use, e.g. [rotate-acm-certificate#steps].
- If the excerpts do not answer the question, reply exactly: NOT_COVERED
- Never invent commands, hostnames, account ids or thresholds.
- Call out any approval, change-ticket or rollback step the runbook requires."""

NOT_COVERED_MESSAGE = (
    "The runbooks don't cover this. Check with the platform team, and consider writing a runbook for it."
)

_CITATION = re.compile(r"\[([a-z0-9\-]+#[a-z0-9\-]+)\]")


@dataclass
class Answer:
    question: str
    answer: str
    sources: list[str] = field(default_factory=list)
    refused: bool = False
    provider: str = ""


class OpsPilot:
    def __init__(self, retriever: Retriever, llm: LLM, top_k: int = 4, min_score: float = 0.18):
        self.retriever = retriever
        self.llm = llm
        self.top_k = top_k
        self.min_score = min_score

    def ask(self, question: str) -> Answer:
        question = question.strip()
        if not question:
            raise ValueError("Question is empty")

        hits = self.retriever.search(question, self.top_k)
        relevant = [h for h in hits if h.score >= self.min_score]
        if not relevant:
            # Nothing close enough: refuse before spending a model call that would only guess.
            return Answer(question, NOT_COVERED_MESSAGE, refused=True, provider=self.llm.name)

        context = "\n\n---\n\n".join(h.chunk.as_context() for h in relevant)
        user = f"Runbook excerpts:\n\n{context}\n\nQuestion: {question}"
        text = self.llm.generate(SYSTEM_PROMPT, user, relevant).strip()

        if text.startswith("NOT_COVERED"):
            return Answer(question, NOT_COVERED_MESSAGE, refused=True, provider=self.llm.name)

        allowed = {h.chunk.source_id for h in relevant}
        cited = [s for s in dict.fromkeys(_CITATION.findall(text)) if s in allowed]
        # If the model cited nothing usable, fall back to the sections it was given.
        sources = cited or [h.chunk.source_id for h in relevant]
        return Answer(question, text, sources=sources, provider=self.llm.name)


def build(settings: Settings | None = None) -> OpsPilot:
    settings = settings or Settings()
    chunks = load_runbooks(settings.runbooks_dir)

    if settings.retriever == "bedrock" or settings.llm_provider == "bedrock":
        import boto3

        bedrock = boto3.client("bedrock-runtime", region_name=settings.aws_region)
    else:
        bedrock = None

    if settings.retriever == "bedrock":
        retriever: Retriever = BedrockEmbeddingRetriever(chunks, bedrock, settings.bedrock_embed_model_id)
    else:
        retriever = TfidfRetriever(chunks)

    if settings.llm_provider == "bedrock":
        llm: LLM = BedrockLLM(bedrock, settings.bedrock_model_id)
    elif settings.llm_provider == "anthropic":
        import anthropic

        llm = AnthropicLLM(anthropic.Anthropic(), settings.anthropic_model)
    else:
        llm = OfflineLLM()

    return OpsPilot(retriever, llm, top_k=settings.top_k, min_score=settings.min_score)


__all__ = ["NOT_COVERED_MESSAGE", "SYSTEM_PROMPT", "Answer", "Hit", "OpsPilot", "build"]
