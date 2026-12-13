"""Клиент LLM по OpenAI-совместимому API Chat Completions."""

import httpx
from openai import OpenAI

from architecture_pro_rag.rag.config import Settings


class Llm:
    def __init__(self, settings: Settings):
        self._model = settings.llm_model
        self._client = OpenAI(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            timeout=settings.llm_timeout,
            # Локальная модель не должна идти через HTTP-прокси из окружения.
            http_client=httpx.Client(trust_env=False, timeout=settings.llm_timeout),
        )

    def complete(self, messages: list[dict[str, str]]) -> str:
        response = self._client.chat.completions.create(
            model=self._model, messages=messages, temperature=0
        )
        return response.choices[0].message.content or ""
