"""Stan aplikacji dla `GET /api/health` (i później healthchecku w Dockerze)."""

import logging

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.schemas.system import HealthOut

logger = logging.getLogger(__name__)


def database_ok(session: Session) -> bool:
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.warning("Brak połączenia z bazą danych", exc_info=True)
        session.rollback()
        return False
    return True


def check(session: Session) -> HealthOut:
    db = "ok" if database_ok(session) else "error"
    return HealthOut(status=db, database=db)
