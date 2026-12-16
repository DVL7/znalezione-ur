from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# .env leży w katalogu głównym repozytorium
ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str
    # SecretStr, żeby sekret nie trafił przypadkiem do logów
    secret_key: SecretStr = Field(min_length=32)
    jwt_secret_key: SecretStr = Field(min_length=32)

    test_database_url: str | None = None

    frontend_url: str = "http://localhost:5173"
    upload_dir: Path = Path("uploads")
    max_upload_mb: int = Field(default=5, ge=1)

    # lokalnie Mailpit
    mail_server: str = "localhost"
    mail_port: int = 1025
    mail_from: str = "noreply@znalezione.local"

    # ai_enabled=False: atrapa zamiast llama.cpp
    ai_enabled: bool = False
    ai_url: str = "http://localhost:8080"

    testing: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
