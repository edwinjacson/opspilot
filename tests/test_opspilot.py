import io
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from opspilot import api
from opspilot.ingest import chunk_markdown, load_runbooks
from opspilot.llm import BedrockLLM, OfflineLLM
from opspilot.rag import NOT_COVERED_MESSAGE, OpsPilot
from opspilot.retriever import BedrockEmbeddingRetriever, TfidfRetriever

RUNBOOKS = Path(__file__).resolve().parents[1] / "runbooks"


@pytest.fixture(scope="module")
def chunks():
    return load_runbooks(RUNBOOKS)


class ScriptedLLM:
    """Stands in for a real model so tests are deterministic and need no credentials."""

    name = "scripted"

    def __init__(self, reply):
        self.reply = reply
        self.calls = []

    def generate(self, system, user, hits):
        self.calls.append(user)
        return self.reply(hits) if callable(self.reply) else self.reply


def test_chunks_keep_title_and_section():
    md = "# My runbook\n\nIntro.\n\n## Steps\n\n1. Do a thing\n\n## Rollback\n\nUndo it."
    chunks = chunk_markdown("my-runbook", md)
    assert [c.section for c in chunks] == ["Overview", "Steps", "Rollback"]
    assert chunks[1].source_id == "my-runbook#steps"
    assert chunks[1].title == "My runbook"


def test_long_sections_are_split():
    md = "# T\n\n## S\n\n" + "\n\n".join(["word " * 100] * 6)
    assert len(chunk_markdown("t", md, max_chars=1200)) > 1


def test_tfidf_finds_the_right_runbook(chunks):
    hits = TfidfRetriever(chunks).search("pipelines say no agent found in pool", 3)
    assert hits[0].chunk.doc == "ado-agent-cleanup"


def test_answer_cites_only_retrieved_sources(chunks):
    def reply(hits):
        return f"Do the steps [{hits[0].chunk.source_id}] and [made-up#source]"

    pilot = OpsPilot(TfidfRetriever(chunks), ScriptedLLM(reply))
    result = pilot.ask("how do I drain an EKS node")
    assert not result.refused
    assert result.sources and all(s.startswith("eks-node-group-drain") for s in result.sources)
    assert "made-up#source" not in result.sources


def test_refuses_without_calling_model_when_nothing_relevant(chunks):
    llm = ScriptedLLM("should not be called")
    result = OpsPilot(TfidfRetriever(chunks), llm).ask("recommend a pizza place")
    assert result.refused and result.answer == NOT_COVERED_MESSAGE
    assert llm.calls == []


def test_model_can_decline(chunks):
    result = OpsPilot(TfidfRetriever(chunks), ScriptedLLM("NOT_COVERED")).ask("how do I drain an EKS node")
    assert result.refused


def test_offline_mode_returns_runbook_text(chunks):
    result = OpsPilot(TfidfRetriever(chunks), OfflineLLM()).ask("rotate the CI load balancer certificate")
    assert "rotate-acm-certificate" in result.answer


def test_empty_question_rejected(chunks):
    with pytest.raises(ValueError):
        OpsPilot(TfidfRetriever(chunks), OfflineLLM()).ask("   ")


class FakeBedrock:
    """Minimal stand-in for the boto3 bedrock-runtime client."""

    VOCAB = ("certificate", "agent", "rds", "ami", "drain", "incident", "pizza")

    def invoke_model(self, modelId, body, **_):
        text = json.loads(body)["inputText"].lower()
        vector = [float(text.count(w)) + 0.01 for w in self.VOCAB]
        return {"body": io.BytesIO(json.dumps({"embedding": vector}).encode())}

    def converse(self, **kwargs):
        assert kwargs["inferenceConfig"]["temperature"] == 0
        return {"output": {"message": {"content": [{"text": "answer [x#y]"}]}}}


def test_bedrock_retriever_and_llm(chunks):
    client = FakeBedrock()
    retriever = BedrockEmbeddingRetriever(chunks, client, "amazon.titan-embed-text-v2:0")
    assert retriever.search("drain drain node", 1)[0].chunk.doc == "eks-node-group-drain"
    assert BedrockLLM(client, "model").generate("s", "u", []) == "answer [x#y]"


def test_api(monkeypatch, chunks):
    monkeypatch.setattr(api, "get_pilot", lambda: OpsPilot(TfidfRetriever(chunks), OfflineLLM()))
    client = TestClient(api.app)
    assert client.get("/healthz").json()["status"] == "ok"
    body = client.post("/ask", json={"question": "how do I upgrade the shared MySQL RDS"}).json()
    assert body["sources"][0].startswith("rds-minor-version-upgrade")
    assert client.post("/ask", json={"question": "x"}).status_code == 422
