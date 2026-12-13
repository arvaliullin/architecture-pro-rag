"""Нарезка базы знаний на чанки и векторный индекс FAISS."""

from architecture_pro_rag.indexing.chunk import Chunk
from architecture_pro_rag.indexing.index import Hit, Index, build, load

__all__ = ["Chunk", "Hit", "Index", "build", "load"]
