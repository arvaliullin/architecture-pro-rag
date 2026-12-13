"""Журнал запросов к боту в JSONL для аналитики покрытия базы."""

import json
from datetime import datetime
from pathlib import Path
from threading import Lock

from architecture_pro_rag.rag.pipeline import Answer

MIN_SUCCESS_LENGTH = 20


class QueryLog:
    def __init__(self, path: Path):
        self._path = path
        self._lock = Lock()
        path.parent.mkdir(parents=True, exist_ok=True)

    def write(
        self,
        question: str,
        answer: Answer | None,
        latency_s: float,
        error: str | None = None,
    ) -> None:
        record = {
            "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
            "question": question,
            "found": bool(answer and answer.sources),
            "chunks": len(answer.sources) if answer else 0,
            "sources": [
                {"chunk_id": s.chunk_id, "score": s.score}
                for s in (answer.sources if answer else [])
            ],
            "answer_length": len(answer.answer) if answer else 0,
            "known": bool(answer and answer.known),
            "success": bool(
                answer and answer.known and len(answer.answer) >= MIN_SUCCESS_LENGTH
            ),
            "filtered": answer.filtered if answer else [],
            "latency_s": round(latency_s, 2),
            "error": error,
        }
        line = json.dumps(record, ensure_ascii=False) + "\n"
        with self._lock, self._path.open("a", encoding="utf-8") as f:
            f.write(line)
