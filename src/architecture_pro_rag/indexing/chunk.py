"""Нарезка markdown-документов базы знаний на чанки с привязкой к источнику."""

import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import tiktoken

MIN_WORDS = 100
TARGET_WORDS = 200
MAX_WORDS = 300
OVERLAP_WORDS = 40
MAX_TOKENS = 480

_HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*$", re.MULTILINE)
_SENTENCE = re.compile(r"\S.*?(?:[.!?][\"')\]]*(?=\s)|(?=\n)|\Z)", re.DOTALL)


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    source: str
    title: str
    section: str
    start: int
    end: int
    text: str


@dataclass(frozen=True)
class _Unit:
    section: str
    start: int
    end: int
    words: int
    tokens: int


def chunk_dir(kb_dir: Path) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(kb_dir.glob("*.md")):
        chunks.extend(chunk_file(path))
    return chunks


def chunk_file(path: Path) -> list[Chunk]:
    return chunk_text(path.read_text(encoding="utf-8"), path.as_posix(), path.stem)


def chunk_text(text: str, source: str, stem: str) -> list[Chunk]:
    title, units = _units(text)
    chunks = []
    for i, group in enumerate(_pack(units)):
        start, end = group[0].start, group[-1].end
        sections = dict.fromkeys(u.section for u in group if u.section)
        chunks.append(
            Chunk(
                chunk_id=f"{stem}:{i:03d}",
                source=source,
                title=title or stem,
                section="; ".join(sections),
                start=start,
                end=end,
                text=text[start:end],
            )
        )
    return chunks


def _units(text: str) -> tuple[str, list[_Unit]]:
    title = ""
    units: list[_Unit] = []
    path: list[tuple[int, str]] = []
    body_start = 0
    for match in [*_HEADING.finditer(text), None]:
        body_end = match.start() if match else len(text)
        section = " / ".join(name for _, name in path)
        for sentence in _SENTENCE.finditer(text, body_start, body_end):
            units.append(
                _Unit(
                    section=section,
                    start=sentence.start(),
                    end=sentence.end(),
                    words=len(sentence.group().split()),
                    tokens=len(_encoding().encode(sentence.group())),
                )
            )
        if match is None:
            break
        level, name = len(match.group(1)), match.group(2)
        if level == 1:
            title = title or name
            path = []
        else:
            path = [(lvl, n) for lvl, n in path if lvl < level] + [(level, name)]
        body_start = match.end()
    return title, units


@cache
def _encoding() -> tiktoken.Encoding:
    return tiktoken.get_encoding("cl100k_base")


def _pack(units: list[_Unit]) -> list[list[_Unit]]:
    """Склеивает предложения в чанки. Новый раздел начинает чанк, если текущий уже не короче MIN_WORDS."""
    groups: list[list[_Unit]] = []
    current: list[_Unit] = []
    fresh = 0
    for unit in units:
        words = _words(current)
        new_section = bool(current) and unit.section != current[-1].section
        if fresh and (
            words >= TARGET_WORDS
            or not _fits(current, [unit])
            or (new_section and words >= MIN_WORDS)
        ):
            groups.append(current)
            current = [] if new_section else _overlap(current)
            if not _fits(current, [unit]):
                current = []
            fresh = 0
        current.append(unit)
        fresh += 1
    if fresh:
        tail = current[-fresh:]
        if groups and _words(tail) < MIN_WORDS and _fits(groups[-1], tail):
            groups[-1] = groups[-1] + tail
        else:
            groups.append(current)
    return groups


def _words(units: list[_Unit]) -> int:
    return sum(u.words for u in units)


def _fits(current: list[_Unit], extra: list[_Unit]) -> bool:
    units = current + extra
    return _words(units) <= MAX_WORDS and sum(u.tokens for u in units) <= MAX_TOKENS


def _overlap(units: list[_Unit]) -> list[_Unit]:
    tail: list[_Unit] = []
    for unit in reversed(units[1:]):
        if _words(tail) + unit.words > OVERLAP_WORDS:
            break
        tail.insert(0, unit)
    return tail
