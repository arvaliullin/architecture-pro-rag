"""HTTP API RAG-бота: GET /health и POST /api/chat."""

import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Lock

import openai
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from architecture_pro_rag.indexing import load
from architecture_pro_rag.indexing.index import MANIFEST_FILE
from architecture_pro_rag.rag.config import Settings
from architecture_pro_rag.rag.guard import ALL_LAYERS, Layer
from architecture_pro_rag.rag.llm import Llm
from architecture_pro_rag.rag.pipeline import Answer, Rag
from architecture_pro_rag.rag.querylog import QueryLog

log = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    guard: list[Layer] = Field(default_factory=lambda: list(ALL_LAYERS))


class _Reloader:
    """Перезагружает индекс, когда updater подменил manifest.json."""

    def __init__(self, rag: Rag, index_dir: Path):
        self._rag = rag
        self._index_dir = index_dir
        self._mtime = self._manifest_mtime()
        self._lock = Lock()

    def refresh(self) -> None:
        mtime = self._manifest_mtime()
        if mtime is None or mtime == self._mtime:
            return
        with self._lock:
            if mtime == self._mtime:
                return
            try:
                index = load(self._index_dir, model=self._rag.index.model)
            except (OSError, ValueError):
                log.exception("index reload failed, keeping the current index")
                return
            self._rag.swap(index)
            self._mtime = mtime
            log.info("index reloaded: %d chunks", len(index))

    def _manifest_mtime(self) -> int | None:
        try:
            return (self._index_dir / MANIFEST_FILE).stat().st_mtime_ns
        except FileNotFoundError:
            return None


def create_app(settings: Settings) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        index = load(settings.rag_index_dir)
        log.info("index loaded: %d chunks from %s", len(index), settings.rag_index_dir)
        app.state.rag = Rag(index, Llm(settings), settings.rag_top_k)
        app.state.reloader = _Reloader(app.state.rag, settings.rag_index_dir)
        app.state.query_log = QueryLog(settings.rag_query_log)
        yield

    app = FastAPI(title="architecture-pro-rag", lifespan=lifespan)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/chat")
    def chat(body: ChatRequest, request: Request) -> Answer:
        request.app.state.reloader.refresh()
        query_log = request.app.state.query_log
        started = time.perf_counter()
        try:
            answer = request.app.state.rag.answer(body.question, body.guard)
        except openai.APIError as e:
            log.exception("llm request failed")
            query_log.write(
                body.question, None, time.perf_counter() - started, error=str(e)
            )
            raise HTTPException(status_code=502, detail="llm request failed")
        query_log.write(body.question, answer, time.perf_counter() - started)
        return answer

    return app
