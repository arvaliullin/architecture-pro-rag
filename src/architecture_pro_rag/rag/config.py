"""Настройки RAG-сервиса из переменных окружения и .env."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    rag_host: str = "127.0.0.1"
    rag_port: int = 8000
    rag_index_dir: Path = Path("data/index")
    rag_top_k: int = 5
    rag_query_log: Path = Path("logs/queries.jsonl")

    llm_base_url: str = "http://127.0.0.1:12434/engines/v1"
    llm_model: str = "ai/qwen2.5:7B-Q4_K_M"
    llm_api_key: str = "local"
    llm_timeout: float = 120
