# Задание 4. RAG-бот с few-shot и Chain-of-Thought

Бот кодирует вопрос той же моделью E5, что и [индекс](03-vector-index.md), находит 5 ближайших чанков в FAISS и передает их вместе с промптом в `ai/qwen2.5:7B-Q4_K_M`. Модель работает в Docker Model Runner на GPU Apple. Диалоги в [books/rag.ipynb](../books/rag.ipynb).

System-промпт велит сначала рассуждать и всегда писать шаги со ссылками на фрагменты вида `[2] crimson-feast:001`, а затем ответ, и только по найденным фрагментам. Few-shot содержит два примера из базы: с ответом (`ashen-seat:000`) и с ответом `Я не знаю` (`merantis:005`).

## Запуск

```bash
docker desktop enable model-runner --tcp 12434
make up
```

REST API `POST /api/chat` на http://127.0.0.1:8000, веб-чат на http://127.0.0.1:8080.

## Диалоги

![Успешные ответы](images/rag-chat-answers.png)

![Ответы "Я не знаю"](images/rag-chat-unknown.png)

Ограничения 7B-модели: в ответы попадают английские слова, противоречивые факты из базы не разрешаются.
