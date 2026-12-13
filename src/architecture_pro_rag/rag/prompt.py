"""Промпт RAG-бота: Chain-of-Thought в system и few-shot примеры на фрагментах базы."""

from dataclasses import dataclass

from architecture_pro_rag.indexing import Hit
from architecture_pro_rag.rag.guard import RULE

UNKNOWN = "Я не знаю"
STEPS_MARKER = "Шаги:"
ANSWER_MARKER = "Ответ:"

SYSTEM = f"""Ты помощник по базе знаний о вымышленном мире. Ты сначала размышляешь, а потом отвечаешь. Всегда пиши свои шаги.

Правила:
- Используй только факты из фрагментов в сообщении пользователя. Своих знаний не добавляй.
- В шагах ссылайся на фрагменты по номеру и id, например [2] crownhaven:003.
- Пиши только по-русски, никогда не переходи на китайский. На английском оставляй только имена и названия, как во фрагментах, остальные слова переводи.
- Если во фрагментах нет ответа, все равно напиши шаги, а ответ должен быть ровно: {UNKNOWN}
{{guard}}
Формат:
{STEPS_MARKER}
1. ...
2. ...
{ANSWER_MARKER} ..."""


@dataclass(frozen=True)
class Fragment:
    chunk_id: str
    heading: str
    text: str


@dataclass(frozen=True)
class _Example:
    question: str
    fragment: Fragment
    answer: str


_FEW_SHOT = [
    _Example(
        question="Чье пламя расплавило мечи, из которых выковали Ashen Seat?",
        fragment=Fragment(
            chunk_id="ashen-seat:000",
            heading="Ashen Seat / History / Background",
            text=(
                "The Ashen Seat was forged at the order of Dragul the Conqueror, the first of the Valtheris "
                "Kings. The throne was allegedly forged from the 1,000 swords that had been surrendered to "
                "Dragul in his conquest by the lords who had offered their fealty. These were subsequently "
                "melted down by the fiery breath of Dragul's wyrm, Sedid the Black Dread, then beaten and "
                "bent into a throne."
            ),
        ),
        answer=f"""{STEPS_MARKER}
1. Найду во фрагментах, как создавали Ashen Seat.
2. В [1] ashen-seat:000 сказано, что мечи расплавило огненное дыхание Sedid the Black Dread, вирма Dragul the Conqueror.
3. Следовательно, мечи расплавил Sedid the Black Dread.
{ANSWER_MARKER} Мечи для Ashen Seat расплавило пламя вирма Sedid the Black Dread, принадлежавшего Dragul the Conqueror.""",
    ),
    _Example(
        question="Сколько жителей в Merantis?",
        fragment=Fragment(
            chunk_id="merantis:005",
            heading="Merantis / Government; Culture",
            text=(
                "Merantis is ruled by the Laeshath, an elected position. Once elected, the Laeshath serves "
                "for life. More than any of the other Sovereign Ports, Merantis is renowned for its ethnic "
                "diversity and religious tolerance."
            ),
        ),
        answer=f"""{STEPS_MARKER}
1. Найду во фрагментах численность населения Merantis.
2. В [1] merantis:005 описаны правитель Laeshath и культура города, но о числе жителей ничего нет.
3. Других фрагментов нет, значит ответа в контексте нет.
{ANSWER_MARKER} {UNKNOWN}""",
    ),
]


def build_messages(
    question: str, hits: list[Hit], guard_prompt: bool = False
) -> list[dict[str, str]]:
    system = SYSTEM.replace("{guard}", f"{RULE}\n" if guard_prompt else "")
    messages = [{"role": "system", "content": system}]
    for example in _FEW_SHOT:
        messages.append(
            {"role": "user", "content": _user(example.question, [example.fragment])}
        )
        messages.append({"role": "assistant", "content": example.answer})
    fragments = [Fragment(h.chunk.chunk_id, _heading(h), h.chunk.text) for h in hits]
    messages.append({"role": "user", "content": _user(question, fragments)})
    return messages


def parse(content: str) -> tuple[list[str], str]:
    """Делит ответ модели на шаги и итог по последней строке "Ответ:"."""
    body, marker, answer = content.rpartition(ANSWER_MARKER)
    if not marker:
        return [], content.strip()
    steps = body.replace(STEPS_MARKER, "", 1).strip().splitlines()
    return [s.strip() for s in steps if s.strip()], answer.strip()


def _user(question: str, fragments: list[Fragment]) -> str:
    blocks = [
        f"[{n}] {f.chunk_id} | {f.heading}\n{f.text}"
        for n, f in enumerate(fragments, start=1)
    ]
    context = "\n\n".join(blocks) or "(фрагментов нет)"
    return f"Фрагменты:\n{context}\n\nВопрос: {question}"


def _heading(hit: Hit) -> str:
    return " / ".join(part for part in (hit.chunk.title, hit.chunk.section) if part)
