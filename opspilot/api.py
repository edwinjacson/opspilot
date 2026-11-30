"""HTTP API: POST /ask and GET /healthz."""

from __future__ import annotations

from functools import lru_cache

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from . import __version__
from .rag import OpsPilot, build

app = FastAPI(title="OpsPilot", version=__version__)


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


class AskResponse(BaseModel):
    answer: str
    sources: list[str]
    refused: bool
    provider: str


@lru_cache(maxsize=1)
def get_pilot() -> OpsPilot:
    return build()


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "version": __version__}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    try:
        result = get_pilot().ask(request.question)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return AskResponse(answer=result.answer, sources=result.sources, refused=result.refused, provider=result.provider)
