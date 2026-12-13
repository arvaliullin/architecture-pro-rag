"""Точки входа пакета."""

import argparse
from pathlib import Path

from architecture_pro_rag.indexing.index import MODEL_NAME, build


def build_index() -> None:
    parser = argparse.ArgumentParser(
        description="Построить векторный индекс базы знаний"
    )
    parser.add_argument(
        "--kb",
        type=Path,
        action="append",
        help="каталог с markdown-документами, можно указать несколько раз "
        "(по умолчанию data/knowledge_base и data/injected)",
    )
    parser.add_argument(
        "--out", type=Path, default=Path("data/index"), help="каталог для индекса"
    )
    parser.add_argument(
        "--model", default=MODEL_NAME, help="модель эмбеддингов Sentence Transformers"
    )
    args = parser.parse_args()

    kb_dirs = args.kb or [Path("data/knowledge_base"), Path("data/injected")]
    manifest = build(kb_dirs, args.out, args.model)
    print(
        f"{manifest['chunks']} chunks from {manifest['documents']} documents, "
        f"dim {manifest['dimension']}, embeddings {manifest['embedding_seconds']}s "
        f"on {manifest['device']}, total {manifest['total_seconds']}s -> {args.out}"
    )
