"""HTTP API RAG-бота: GET /health и POST /api/chat."""

import logging
from contextlib import asynccontextmanager

import openai
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from architecture_pro_rag.indexing import load
from architecture_pro_rag.rag.config import Settings
from architecture_pro_rag.rag.guard import ALL_LAYERS, Layer
from architecture_pro_rag.rag.llm import Llm
from architecture_pro_rag.rag.pipeline import Answer, Rag

log = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    guard: list[Layer] = Field(default_factory=lambda: list(ALL_LAYERS))


def create_app(settings: Settings) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        index = load(settings.rag_index_dir)
        log.info("index loaded: %d chunks from %s", len(index), settings.rag_index_dir)
        app.state.rag = Rag(index, Llm(settings), settings.rag_top_k)
        yield

    app = FastAPI(title="architecture-pro-rag", lifespan=lifespan)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/chat")
    def chat(body: ChatRequest, request: Request) -> Answer:
        try:
            return request.app.state.rag.answer(body.question, body.guard)
        except openai.APIError:
            log.exception("llm request failed")
            raise HTTPException(status_code=502, detail="llm request failed")

    return app
