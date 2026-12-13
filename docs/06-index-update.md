# Задание 6. Автоматическое обновление базы знаний

Источник документов: бакет `knowledge-base` в MinIO. При первом `make up` в него загружаются [база знаний](../data/knowledge_base/) и [вредоносный документ](../data/injected/). Новые документы добавляются через консоль http://127.0.0.1:9011 (`minioadmin`) или `make upload FILE=doc.md`.

![Обновление индекса](images/index-update.png)

[Исходный код диаграммы](schemas/index-update.puml)

## Скрипт update-index

Скрипт сравнивает ETag объектов бакета с `sources` в `manifest.json`. Чанки измененных и удаленных документов он убирает из FAISS, а новые и измененные документы режет на чанки, как в [задании 3](03-vector-index.md), и добавляет их эмбеддинги. Индекс пишется в `data/index.tmp` и подменяет `data/index` целиком. RAG замечает новый `manifest.json` и перезагружает индекс без перезапуска.

Контейнер `updater` запускает скрипт через [supercronic](https://github.com/aptible/supercronic) каждый день в 6:00 по Москве, вручную через `make update`. Ошибка S3 повторяется 3 раза. Если она осталась, скрипт пишет `ERROR` и завершается с кодом 1, старый индекс остается рабочим, следующая попытка будет по расписанию.

## Лог

Лог пишется в `logs/update.log` и `docker logs architecture-pro-rag-updater`. Ниже добавление, изменение и удаление [тестового документа](../data/updates/emberfall-tournament.md), затем запуск с остановленным MinIO:

```text
2026-12-13 21:21:50,069 INFO update started: s3://knowledge-base at minio:9000 -> data/index
2026-12-13 21:22:00,647 INFO index updated at 2026-12-13T21:22:00+03:00, 1 files added, 0 changed, 0 deleted, 1 chunks added, 0 removed, 448 chunks total, index 1.3 MB, 0 errors
2026-12-13 21:22:00,648 INFO update finished in 10.6 s
2026-12-13 21:22:26,043 INFO index updated at 2026-12-13T21:22:26+03:00, 0 files added, 1 changed, 0 deleted, 1 chunks added, 1 removed, 448 chunks total, index 1.3 MB, 0 errors
2026-12-13 21:22:31,808 INFO index updated at 2026-12-13T21:22:31+03:00, 0 files added, 0 changed, 1 deleted, 0 chunks added, 1 removed, 447 chunks total, index 1.3 MB, 0 errors
2026-12-13 21:24:06,164 ERROR index update failed at 2026-12-13T21:24:06+03:00, 1 errors
```

После добавления документа бот без перезапуска ответил на вопрос о турнире со ссылкой на `emberfall-tournament:000`, а до этого отвечал `Я не знаю`.
