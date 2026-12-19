from flask_openapi3 import APIBlueprint, Tag

from app.db import get_session
from app.schemas.system import HealthOut
from app.services import health

bp = APIBlueprint(
    "system",
    __name__,
    url_prefix="/api",
    abp_tags=[Tag(name="system", description="Stan aplikacji")],
)


@bp.get(
    "/health",
    summary="Stan API i bazy danych",
    responses={200: HealthOut, 503: HealthOut},
)
def get_health():
    result = health.check(get_session())
    return result.model_dump(), 200 if result.status == "ok" else 503
