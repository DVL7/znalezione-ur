from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# .env leży w roocie
ROOT_DIR = Path(__file__).resolve().parents[2]


# Ustawienia aplikacji.
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Baza danych i sekrety (wymagane). SecretStr ukrywa wartość w logach i print().
    database_url: str
    secret_key: SecretStr = Field(min_length=32)
    jwt_secret_key: SecretStr = Field(min_length=32)

    # Osobna baza dla pytest; conftest.py odmówi pracy, gdy to ta sama baza.
    test_database_url: str | None = None

    # Front i pliki. max_upload_mb to limit jednego zdjęcia w serwisie plików.
    frontend_url: str = "http://localhost:5173"
    upload_dir: Path = Path("uploads")
    max_upload_mb: int = Field(default=5, ge=1)

    # Poczta (lokalnie Mailpit)
    mail_server: str = "localhost"
    mail_port: int = 1025
    mail_from: str = "noreply@znalezione.local"

    # Moduł AI (llama.cpp); wyłączony = atrapa
    ai_enabled: bool = False
    ai_url: str = "http://localhost:8080"

    # Tryb testów (ustawiany w conftest.py)
    testing: bool = False


# Jeden obiekt ustawień na proces (lru_cache zapamiętuje wynik).
# Używane przez create_app i przez Alembica (migrations/env.py).
@lru_cache
def get_settings() -> Settings:
    return Settings()
