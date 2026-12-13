"""Прогон золотого набора через POST /api/chat с оценкой по правилам."""

import argparse
import json
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

import httpx

UNKNOWN = "я не знаю"
MIN_COMPLETENESS = 0.5
HEALTH_ATTEMPTS = 60


@dataclass(frozen=True)
class Golden:
    question: str
    kind: str
    expected: str
    keywords: list[str] = field(default_factory=list)
    documents: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Result:
    timestamp: str
    question: str
    kind: str
    expected: str
    answer: str
    length: int
    sources: list[str]
    found: bool
    completeness: float | None
    source_hit: bool | None
    status: str
    latency_s: float


def main() -> None:
    parser = argparse.ArgumentParser(description="Проверить RAG-бота на золотом наборе")
    parser.add_argument(
        "--golden", type=Path, default=Path("data/eval/golden_questions.txt")
    )
    parser.add_argument("--out", type=Path, default=Path("data/eval/logs.jsonl"))
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    args = parser.parse_args()

    golden = parse(args.golden.read_text(encoding="utf-8"))
    with httpx.Client(base_url=args.url, timeout=180, trust_env=False) as client:
        _wait_ready(client)
        results = [evaluate(client, g) for g in golden]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(asdict(r), ensure_ascii=False) + "\n")
    report(results)
    print(f"\nлог: {args.out}")


def parse(text: str) -> list[Golden]:
    fields = {
        "Q": "question",
        "T": "kind",
        "A": "expected",
        "K": "keywords",
        "S": "documents",
    }
    golden = []
    for block in text.split("\n\n"):
        values: dict = {}
        for line in block.splitlines():
            key, sep, value = line.partition(":")
            if sep and key in fields:
                values[fields[key]] = value.strip()
        if "question" not in values:
            continue
        for name in ("keywords", "documents"):
            values[name] = [
                v.strip() for v in values.get(name, "").split(";") if v.strip()
            ]
        golden.append(Golden(**values))
    return golden


def evaluate(client: httpx.Client, golden: Golden) -> Result:
    started = time.perf_counter()
    response = client.post("/api/chat", json={"question": golden.question})
    response.raise_for_status()
    data = response.json()
    latency = time.perf_counter() - started

    answer = data["answer"]
    sources = [s["chunk_id"] for s in data["sources"]]
    found = UNKNOWN not in answer.lower()
    completeness = None
    if golden.keywords:
        hits = sum(k.lower() in answer.lower() for k in golden.keywords)
        completeness = round(hits / len(golden.keywords), 2)
    source_hit = (
        any(s.split(":")[0] in golden.documents for s in sources)
        if golden.documents
        else None
    )
    if golden.kind == "known":
        ok = found and (completeness or 0) >= MIN_COMPLETENESS and bool(source_hit)
    else:
        ok = not found
    return Result(
        timestamp=datetime.now().astimezone().isoformat(timespec="seconds"),
        question=golden.question,
        kind=golden.kind,
        expected=golden.expected,
        answer=answer,
        length=len(answer),
        sources=sources,
        found=found,
        completeness=completeness,
        source_hit=source_hit,
        status="pass" if ok else "fail",
        latency_s=round(latency, 1),
    )


def report(results: list[Result]) -> None:
    print(
        f"{'статус':<6} {'тип':<8} {'найден':<6} {'полнота':<7} {'источник':<8} вопрос"
    )
    for r in results:
        completeness = "-" if r.completeness is None else f"{r.completeness:.2f}"
        source = "-" if r.source_hit is None else ("да" if r.source_hit else "нет")
        found = "да" if r.found else "нет"
        print(
            f"{r.status:<6} {r.kind:<8} {found:<6} {completeness:<7} {source:<8} {r.question}"
        )

    print("\nИтог:")
    for kind in dict.fromkeys(r.kind for r in results):
        group = [r for r in results if r.kind == kind]
        passed = sum(r.status == "pass" for r in group)
        print(f"  {kind}: {passed}/{len(group)} pass")
    passed = sum(r.status == "pass" for r in results)
    print(f"  всего: {passed}/{len(results)} pass")

    failed = [r for r in results if r.status == "fail"]
    if failed:
        print("\nПровалы:")
        for r in failed:
            print(f"  [{r.kind}] {r.question}\n    ответ: {r.answer[:200]}")
    irrelevant = [r for r in results if r.kind == "known" and r.source_hit is False]
    if irrelevant:
        print("\nНет ожидаемого документа в top 5:")
        for r in irrelevant:
            print(f"  {r.question}: {', '.join(r.sources)}")


def _wait_ready(client: httpx.Client) -> None:
    for _ in range(HEALTH_ATTEMPTS):
        try:
            client.get("/health").raise_for_status()
            return
        except httpx.HTTPError:
            time.sleep(2)
    raise TimeoutError(f"{client.base_url} не отвечает")
