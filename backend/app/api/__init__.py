"""Endpointy (blueprinty). Endpoint tylko przyjmuje dane i woła serwis.

Kontrolę ról na blueprintach `me`, `staff` i `admin` dokłada T07; tutaj jest
tylko oznaczenie w Swaggerze, że wymagają tokenu.
"""

from flask_openapi3 import OpenAPI

# Kłódka w Swaggerze: token z przycisku Authorize idzie w nagłówku Bearer.
JWT_SECURITY = [{"jwt": []}]


def register_blueprints(app: OpenAPI) -> None:
    from app.api import admin, auth, me, public, staff, system

    for module in (system, public, auth, me, staff, admin):
        app.register_api(module.bp)
