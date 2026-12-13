"""Точка входа RAG-сервиса."""

import logging

import uvicorn

from architecture_pro_rag.rag.config import Settings
from architecture_pro_rag.rag.server import create_app


def serve() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"
    )
    for name in ("httpx", "httpx2", "huggingface_hub"):
        logging.getLogger(name).setLevel(logging.WARNING)
    settings = Settings()
    uvicorn.run(create_app(settings), host=settings.rag_host, port=settings.rag_port)
