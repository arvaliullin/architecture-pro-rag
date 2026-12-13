"""Векторный индекс базы знаний: эмбеддинги multilingual-e5-base в FAISS IndexFlatIP."""

import json
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from architecture_pro_rag.indexing.chunk import Chunk, chunk_dir

MODEL_NAME = "intfloat/multilingual-e5-base"
MODEL_URL = "https://huggingface.co/intfloat/multilingual-e5-base"

INDEX_FILE = "index.faiss"
CHUNKS_FILE = "chunks.jsonl"
MANIFEST_FILE = "manifest.json"


@dataclass(frozen=True)
class Hit:
    score: float
    chunk: Chunk


class Index:
    def __init__(
        self, index: faiss.Index, chunks: list[Chunk], model: SentenceTransformer
    ):
        self._index = index
        self._chunks = chunks
        self._model = model

    def __len__(self) -> int:
        return len(self._chunks)

    def search(self, query: str, k: int = 4) -> list[Hit]:
        vector = _encode(self._model, [f"query: {query}"])
        scores, ids = self._index.search(vector, k)
        return [
            Hit(float(s), self._chunks[i]) for s, i in zip(scores[0], ids[0]) if i >= 0
        ]


def build(kb_dirs: list[Path], out_dir: Path, model_name: str = MODEL_NAME) -> dict:
    started = time.perf_counter()
    chunks = [chunk for kb_dir in kb_dirs for chunk in chunk_dir(kb_dir)]
    if not chunks:
        raise ValueError(f"no markdown documents in {', '.join(map(str, kb_dirs))}")

    model = SentenceTransformer(model_name)
    encode_started = time.perf_counter()
    vectors = _encode(model, [_passage(c) for c in chunks])
    encode_seconds = time.perf_counter() - encode_started

    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)

    out_dir.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(out_dir / INDEX_FILE))
    with (out_dir / CHUNKS_FILE).open("w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write(json.dumps(asdict(chunk), ensure_ascii=False) + "\n")

    manifest = {
        "model": model_name,
        "model_url": MODEL_URL if model_name == MODEL_NAME else None,
        "dimension": int(vectors.shape[1]),
        "metric": "inner product of normalized vectors (cosine)",
        "documents": len({c.source for c in chunks}),
        "chunks": len(chunks),
        "device": str(model.device),
        "embedding_seconds": round(encode_seconds, 2),
        "total_seconds": round(time.perf_counter() - started, 2),
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    (out_dir / MANIFEST_FILE).write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def load(index_dir: Path) -> Index:
    manifest = json.loads((index_dir / MANIFEST_FILE).read_text(encoding="utf-8"))
    index = faiss.read_index(str(index_dir / INDEX_FILE))
    with (index_dir / CHUNKS_FILE).open(encoding="utf-8") as f:
        chunks = [Chunk(**json.loads(line)) for line in f]
    if index.ntotal != len(chunks):
        raise ValueError(
            f"{INDEX_FILE} has {index.ntotal} vectors, {CHUNKS_FILE} has {len(chunks)} chunks"
        )
    return Index(index, chunks, SentenceTransformer(manifest["model"]))


def _passage(chunk: Chunk) -> str:
    # Местоимения в чанке без названия сущности плохо находятся по имени.
    heading = " / ".join(part for part in (chunk.title, chunk.section) if part)
    return f"passage: {heading}\n\n{chunk.text}"


def _encode(model: SentenceTransformer, texts: list[str]) -> np.ndarray:
    vectors = model.encode(
        texts,
        batch_size=32,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )
    return np.ascontiguousarray(vectors, dtype=np.float32)
