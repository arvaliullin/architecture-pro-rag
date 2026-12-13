# Задание 3. Векторный индекс базы знаний

`make index` режет [базу знаний](../data/knowledge_base/) на чанки, считает эмбеддинги и сохраняет индекс в [data/index/](../data/index/). Примеры поиска в [books/indexing.ipynb](../books/indexing.ipynb).

Модель [multilingual-e5-base](https://huggingface.co/intfloat/multilingual-e5-base) из [задания 1](01-models-and-infrastructure.md), эмбеддинги размером 768. Чанк кодируется с префиксом `passage: ` вместе с названием документа и раздела, запрос с префиксом `query: `.

Чанки собираются из предложений: около 200 слов, максимум 300 слов и 480 токенов под окно модели 512, перекрытие 40 слов. В `chunks.jsonl` у чанка сохранены файл, заголовок, раздел и позиция `start:end` для цитирования.

| Параметр | Значение |
|---|---|
| Индекс | FAISS `IndexFlatIP`, косинус по нормализованным векторам |
| Документов / чанков | 40 / 447, в базе знаний от 98 до 299 слов |
| Генерация | 11.1 с на Apple MPS, эмбеддинги 7.2 с |

| Запрос | Лучший чанк | Оценка |
|---|---|---|
| What was the Ashen Seat made of? | `ashen-seat:000`, трон выкован из мечей | 0.857 |
| Where are the Hollow Brethren based? | `hollow-brethren:000`, гильдия из Merantis | 0.868 |
| Who is Ardan Vell? | `ardan-vell:013`, вводный `ardan-vell:000` третий | 0.839 |
