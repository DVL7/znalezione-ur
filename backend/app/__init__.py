from flask_openapi3 import Info, OpenAPI

from app.config import Settings, get_settings


# Testy mogą podać własne ustawienia, a bez nich ustawienia są czytane z .env.
def create_app(settings: Settings | None = None) -> OpenAPI:
    settings = settings or get_settings()

    # OpenAPI to Flask z automatyczną dokumentacją: schemat OpenAPI i Swagger UI
    # powstają z modeli Pydantic przy endpointach, bez ręcznego pisania.
    # Swagger: /api/docs/swagger, schemat: /api/docs/openapi.json
    app = OpenAPI(
        __name__,
        info=Info(title="ZnalezioneUR API", version="0.1.0"),
        # Schemat "jwt": przycisk Authorize w Swaggerze, token w nagłówku
        # Authorization: Bearer. Chronione endpointy oznaczamy security=[{"jwt": []}].
        security_schemes={
            "jwt": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"},
        },
        doc_prefix="/api/docs",
    )

    # Klucze, które czytają sam Flask i rozszerzenia (np. Flask-JWT-Extended).
    # Tylko tutaj wyciągamy sekrety z SecretStr.
    app.config.update(
        SECRET_KEY=settings.secret_key.get_secret_value(),
        JWT_SECRET_KEY=settings.jwt_secret_key.get_secret_value(),
        MAX_CONTENT_LENGTH=settings.max_upload_mb * 1024 * 1024,  # większy upload → 413
        TESTING=settings.testing,
    )

    # Pełne ustawienia dostępne w reszcie kodu: current_app.extensions["settings"]
    app.extensions["settings"] = settings

    return app
