from flask_openapi3 import Info, OpenAPI

from app.api import register_blueprints
from app.cli import register_cli
from app.config import Settings, get_settings
from app.cors import register_cors
from app.db import init_db
from app.errors import ErrorResponse, register_error_handlers, validation_error_callback
from app.services.files import FileService

MB = 1024 * 1024


class Api(OpenAPI):
    # flask-openapi3 opisuje 422 jako listę błędów Pydantic, a zwracamy
    # ErrorResponse, więc poprawiamy schemat w dokumentacji.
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

    # Swagger: /api/docs/swagger, schemat: /api/docs/openapi.json
    app = Api(
        __name__,
        info=Info(title="ZnalezioneUR API", version="0.1.0"),
        security_schemes={
            "jwt": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"},
        },
        doc_prefix="/api/docs",
        validation_error_status=422,
        validation_error_model=ErrorResponse,
        validation_error_callback=validation_error_callback,
    )

    app.config.update(
        SECRET_KEY=settings.secret_key.get_secret_value(),
        JWT_SECRET_KEY=settings.jwt_secret_key.get_secret_value(),
        # +1 MB na pozostałe pola formularza; za duże zdjęcie odrzuca
        # FileService z dokładniejszym komunikatem.
        MAX_CONTENT_LENGTH=(settings.max_upload_mb + 1) * MB,
        TESTING=settings.testing,
    )
    app.json.sort_keys = False

    app.extensions["settings"] = settings
    app.extensions["files"] = FileService(
        settings.upload_dir, max_bytes=settings.max_upload_mb * MB
    )

    init_db(app, settings.database_url)
    register_cors(app, settings.frontend_url)
    register_error_handlers(app)
    register_blueprints(app)
    register_cli(app)

    return app
