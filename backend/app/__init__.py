from flask_openapi3 import Info, OpenAPI

from app.api import register_blueprints
from app.config import Settings, get_settings
from app.db import init_db
from app.errors import ErrorResponse, register_error_handlers, validation_error_callback
from app.services.files import FileService

MB = 1024 * 1024


class Api(OpenAPI):
    """OpenAPI z poprawnym opisem odpowiedzi 422 w Swaggerze.

    flask-openapi3 opisuje błąd walidacji jako listę błędów Pydantic, a my
    zwracamy jeden obiekt ``ErrorResponse``, więc podmieniamy schemat.
    """

    def generate_spec_json(self):
        super().generate_spec_json()
        error_ref = {"$ref": f"#/components/schemas/{ErrorResponse.__name__}"}
        for path_item in self.spec_json.get("paths", {}).values():
            for operation in path_item.values():
                if not isinstance(operation, dict):
                    continue
                response = operation.get("responses", {}).get(
                    self.validation_error_status
                )
                if response and "content" in response:
                    response["content"]["application/json"]["schema"] = error_ref


# Testy mogą podać własne ustawienia, a bez nich ustawienia są czytane z .env.
def create_app(settings: Settings | None = None) -> OpenAPI:
    settings = settings or get_settings()

    # OpenAPI to Flask z automatyczną dokumentacją: schemat OpenAPI i Swagger UI
    # powstają z modeli Pydantic przy endpointach, bez ręcznego pisania.
    # Lista dokumentacji: /api/docs/, Swagger: /api/docs/swagger,
    # schemat: /api/docs/openapi.json
    app = Api(
        __name__,
        info=Info(title="ZnalezioneUR API", version="0.1.0"),
        # Schemat "jwt": przycisk Authorize w Swaggerze, token w nagłówku
        # Authorization: Bearer. Chronione endpointy oznaczamy security=[{"jwt": []}].
        security_schemes={
            "jwt": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"},
        },
        doc_prefix="/api/docs",
        # Błędy walidacji Pydantic: 422 w naszym formacie, po polsku.
        validation_error_status=422,
        validation_error_model=ErrorResponse,
        validation_error_callback=validation_error_callback,
    )

    # Klucze, które czytają sam Flask i rozszerzenia (np. Flask-JWT-Extended).
    # Tylko tutaj wyciągamy sekrety z SecretStr.
    app.config.update(
        SECRET_KEY=settings.secret_key.get_secret_value(),
        JWT_SECRET_KEY=settings.jwt_secret_key.get_secret_value(),
        # Całe żądanie może mieć 1 MB więcej niż zdjęcie (pola formularza).
        # Zdjęcie ponad limit odrzuca serwis plików z dokładnym komunikatem,
        # a większe żądanie Flask (413).
        MAX_CONTENT_LENGTH=(settings.max_upload_mb + 1) * MB,
        TESTING=settings.testing,
    )
    # Pola JSON w kolejności ze schematu, a nie alfabetycznie.
    app.json.sort_keys = False

    # Pełne ustawienia dostępne w reszcie kodu: current_app.extensions["settings"]
    app.extensions["settings"] = settings
    # Wspólny serwis plików (T13a): current_app.extensions["files"]
    app.extensions["files"] = FileService(
        settings.upload_dir, max_bytes=settings.max_upload_mb * MB
    )

    init_db(app, settings.database_url)
    register_error_handlers(app)
    register_blueprints(app)

    return app
