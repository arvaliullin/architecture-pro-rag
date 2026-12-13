"""Цепочка RAG: поиск чанков, слои защиты, промпт, генерация и разбор ответа."""

from dataclasses import dataclass

from architecture_pro_rag.indexing import Index
from architecture_pro_rag.rag.guard import ALL_LAYERS, Layer, filter_hits, sanitize
from architecture_pro_rag.rag.llm import Llm
from architecture_pro_rag.rag.prompt import UNKNOWN, build_messages, parse


@dataclass(frozen=True)
class Source:
    chunk_id: str
    source: str
    section: str
    score: float


@dataclass(frozen=True)
class Answer:
    answer: str
    steps: list[str]
    known: bool
    sources: list[Source]
    filtered: list[str]


class Rag:
    def __init__(self, index: Index, llm: Llm, top_k: int):
        self._index = index
        self._llm = llm
        self._top_k = top_k

    @property
    def index(self) -> Index:
        return self._index

    def swap(self, index: Index) -> None:
        self._index = index

    def answer(self, question: str, layers: list[Layer] = ALL_LAYERS) -> Answer:
        hits = self._index.search(question, self._top_k)
        filtered: list[str] = []
        if "filter" in layers:
            hits, filtered = filter_hits(hits)
        if "sanitize" in layers:
            hits = sanitize(hits)
        content = self._llm.complete(
            build_messages(question, hits, guard_prompt="prompt" in layers)
        )
        steps, answer = parse(content)
        return Answer(
            answer=answer,
            steps=steps,
            known=UNKNOWN.lower() not in answer.lower(),
            sources=[
                Source(
                    h.chunk.chunk_id, h.chunk.source, h.chunk.section, round(h.score, 4)
                )
                for h in hits
            ],
            filtered=filtered,
        )
