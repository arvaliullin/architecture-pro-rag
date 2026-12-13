"""RAG-бот: поиск по индексу базы знаний и ответ LLM с few-shot и Chain-of-Thought."""

from architecture_pro_rag.rag.pipeline import Answer, Rag, Source

__all__ = ["Answer", "Rag", "Source"]
