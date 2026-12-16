from flask_openapi3 import OpenAPI

JWT_SECURITY = [{"jwt": []}]


def register_blueprints(app: OpenAPI) -> None:
    from app.api import admin, auth, me, public, staff, system

    for module in (system, public, auth, me, staff, admin):
        app.register_api(module.bp)
