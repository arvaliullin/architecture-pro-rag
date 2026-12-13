"""Цепочка RAG: поиск чанков, промпт, генерация и разбор ответа."""

from dataclasses import dataclass

from architecture_pro_rag.indexing import Index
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


class Rag:
    def __init__(self, index: Index, llm: Llm, top_k: int):
        self._index = index
        self._llm = llm
        self._top_k = top_k

    def answer(self, question: str) -> Answer:
        hits = self._index.search(question, self._top_k)
        content = self._llm.complete(build_messages(question, hits))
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
        )
