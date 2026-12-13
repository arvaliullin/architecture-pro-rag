"""Инкрементное обновление индекса из бакета S3 (MinIO) по ETag объектов."""

import logging
import shutil
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import TypeVar

import faiss
import numpy as np
import urllib3
from minio import Minio
from minio.error import S3Error
from sentence_transformers import SentenceTransformer

from architecture_pro_rag.indexing.chunk import Chunk, chunk_text
from architecture_pro_rag.indexing.config import UpdateSettings
from architecture_pro_rag.indexing.index import (
    INDEX_FILE,
    MANIFEST_FILE,
    MODEL_NAME,
    describe,
    embed,
    read,
    write,
)

ATTEMPTS = 3
RETRY_DELAY = 5

T = TypeVar("T")

log = logging.getLogger("update-index")


@dataclass(frozen=True)
class Report:
    added: int
    changed: int
    deleted: int
    chunks_added: int
    chunks_removed: int
    chunks_total: int
    index_bytes: int


def main() -> None:
    settings = UpdateSettings()
    _setup_logging(settings.update_log)
    started = time.perf_counter()
    log.info(
        "update started: s3://%s at %s -> %s",
        settings.s3_bucket,
        settings.s3_endpoint,
        settings.index_dir,
    )
    try:
        report = update(settings)
    except Exception:
        log.exception("update failed")
        log.error("index update failed at %s, 1 errors", _now())
        log.info("update finished in %.1f s", time.perf_counter() - started)
        sys.exit(1)
    log.info(
        "index updated at %s, %d files added, %d changed, %d deleted, "
        "%d chunks added, %d removed, %d chunks total, index %.1f MB, 0 errors",
        _now(),
        report.added,
        report.changed,
        report.deleted,
        report.chunks_added,
        report.chunks_removed,
        report.chunks_total,
        report.index_bytes / 1024**2,
    )
    log.info("update finished in %.1f s", time.perf_counter() - started)


def update(settings: UpdateSettings) -> Report:
    started = time.perf_counter()
    client = Minio(
        settings.s3_endpoint,
        access_key=settings.s3_access_key,
        secret_key=settings.s3_secret_key,
        secure=settings.s3_secure,
    )
    bucket = settings.s3_bucket
    remote = _retry(lambda: _list(client, bucket))

    index, chunks, manifest = _current(settings.index_dir)
    known: dict[str, str] = manifest.get("sources", {})
    if "sources" not in manifest:
        log.info("index has no S3 sources, rebuilding from the bucket")
        index, chunks = None, []

    added = sorted(k for k in remote if k not in known)
    changed = sorted(k for k in remote if k in known and known[k] != remote[k])
    deleted = sorted(k for k in known if k not in remote)
    log.info(
        "bucket has %d documents: %d new, %d changed, %d deleted",
        len(remote),
        len(added),
        len(changed),
        len(deleted),
    )
    if not (added or changed or deleted) and index is not None:
        return Report(0, 0, 0, 0, 0, len(chunks), _size(settings.index_dir))

    stale = {_source(bucket, k) for k in changed + deleted}
    removed = [i for i, c in enumerate(chunks) if c.source in stale]
    if removed:
        index.remove_ids(np.array(removed, dtype=np.int64))
        chunks = [c for c in chunks if c.source not in stale]

    fresh: list[Chunk] = []
    for key in added + changed:
        text = _retry(lambda key=key: _get(client, bucket, key))
        fresh.extend(chunk_text(text, _source(bucket, key), PurePosixPath(key).stem))
        log.info("%s: %s", key, "new" if key in added else "changed")

    model_name = manifest.get("model", MODEL_NAME)
    model = SentenceTransformer(model_name)
    encode_started = time.perf_counter()
    if fresh:
        vectors = embed(model, fresh)
        if index is None:
            index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)
    if index is None:
        raise ValueError(f"bucket {bucket} has no markdown documents")
    chunks += fresh

    manifest = describe(
        model_name,
        model,
        index,
        chunks,
        time.perf_counter() - encode_started,
        time.perf_counter() - started,
    )
    manifest["sources"] = remote
    _replace(settings.index_dir, index, chunks, manifest)
    return Report(
        len(added),
        len(changed),
        len(deleted),
        len(fresh),
        len(removed),
        len(chunks),
        _size(settings.index_dir),
    )


def _list(client: Minio, bucket: str) -> dict[str, str]:
    return {
        o.object_name: o.etag
        for o in client.list_objects(bucket, recursive=True)
        if o.object_name.endswith(".md")
    }


def _get(client: Minio, bucket: str, key: str) -> str:
    response = client.get_object(bucket, key)
    try:
        return response.read().decode("utf-8")
    finally:
        response.close()
        response.release_conn()


def _retry(call: Callable[[], T]) -> T:
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return call()
        except (S3Error, urllib3.exceptions.HTTPError) as e:
            if attempt == ATTEMPTS:
                raise
            log.warning("S3 request failed (%s), retry %d/%d", e, attempt, ATTEMPTS - 1)
            time.sleep(RETRY_DELAY)
    raise AssertionError("unreachable")


def _current(index_dir: Path) -> tuple[faiss.Index | None, list[Chunk], dict]:
    if not (index_dir / MANIFEST_FILE).exists():
        return None, [], {}
    return read(index_dir)


def _replace(
    index_dir: Path, index: faiss.Index, chunks: list[Chunk], manifest: dict
) -> None:
    """Пишет индекс во временный каталог и подменяет им старый двумя rename."""
    tmp = index_dir.with_name(f"{index_dir.name}.tmp")
    old = index_dir.with_name(f"{index_dir.name}.old")
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.rmtree(old, ignore_errors=True)
    write(tmp, index, chunks, manifest)
    if index_dir.exists():
        index_dir.rename(old)
    tmp.rename(index_dir)
    shutil.rmtree(old, ignore_errors=True)


def _source(bucket: str, key: str) -> str:
    return f"s3://{bucket}/{key}"


def _size(index_dir: Path) -> int:
    return (index_dir / INDEX_FILE).stat().st_size


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _setup_logging(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(path, encoding="utf-8"),
        ],
    )
    for name in ("httpx", "httpx2", "huggingface_hub", "sentence_transformers"):
        logging.getLogger(name).setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.ERROR)
