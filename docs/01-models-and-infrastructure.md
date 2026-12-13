# Задание 1. Выбор моделей и инфраструктуры

## Три конфигурации RAG-бота

Оценка для 10 000 запросов в месяц по 2 000 входных и 300 выходных токенов без кеширования.

| Стек | Ожидаемое качество и скорость | Запуск и расходы на генерацию | CPU / RAM / GPU |
|---|---|---|---|
| [Qwen2.5-7B-Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF) + E5 + FAISS | Краткие ответы по тексту, выше риск ошибок в сложных выводах. GPU ускоряет генерацию | Локальная настройка llama.cpp, расходы на сервер, питание и поддержку | 8 ядер / 32 ГБ / NVIDIA 16 ГБ |
| [GPT-5.4 mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini) + OpenAI Embeddings + ChromaDB | Сопоставление нескольких источников. Быстрый режим без рассуждений | Готовый API, $28,50 в месяц | 4 ядра / 8 ГБ / без GPU |
| [YandexGPT Pro 5.1](https://aistudio.yandex.ru/ru/docs/ai-studio/pricing) + E5 + ChromaDB | Подходит для русскоязычных документов. Задержка зависит от сети | Готовый API, 18 400 руб. в месяц | 8 ядер / 16 ГБ / без GPU |

## Эмбеддинги

| Модель | Скорость и стоимость индексации | Поиск на MIRACL по данным авторов |
|---|---|---|
| [multilingual-e5-base](https://huggingface.co/intfloat/multilingual-e5-base), Sentence Transformers | На GPU быстрее, чем на CPU. Без доплаты за токены | [62,3%](https://arxiv.org/html/2402.05672v1) |
| [OpenAI text-embedding-3-small](https://developers.openai.com/api/docs/models/text-embedding-3-small) | Скорость ограничена квотами API. $0,02 за 1 млн токенов | [44,0%](https://openai.com/index/new-embedding-models-and-api-updates/) |

## Векторный поиск

Оба варианта работают на сервере бота.

* [FAISS IndexFlatIP](https://github.com/facebookresearch/faiss/wiki/Faiss-indexes) быстро добавляет векторы без обучения. Точный поиск перебирает весь индекс. Метаданные и сохранение нужно организовать отдельно.
* [ChromaDB](https://docs.trychroma.com/docs/collections/configure) поддерживает фильтры и [автосохранение](https://docs.trychroma.com/docs/run-chroma/clients). Граф HNSW увеличивает расход памяти и замедляет запись, но обычно ускоряет поиск на больших объемах ценой возможных пропусков.

Для разработчиков и поддержки QuantumForge выбираю **Qwen + E5 + FAISS**. Документы остаются в сети компании. Для 100 000 векторов E5 достаточно 293 МиБ без метаданных, поэтому точный поиск доступен без затрат памяти на граф.
