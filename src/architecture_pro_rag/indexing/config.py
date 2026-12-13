"""Настройки обновления индекса из переменных окружения и .env."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class UpdateSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    s3_endpoint: str = "127.0.0.1:9010"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_bucket: str = "knowledge-base"
    s3_secure: bool = False

    index_dir: Path = Path("data/index")
    update_log: Path = Path("logs/update.log")
