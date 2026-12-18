import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import Space
from app.services.common import require_user

logger = logging.getLogger(__name__)


def create(db: Session, data):
    require_user(db, data.owner_id)
    if db.scalar(select(Space.id).where(Space.name == data.name)):
        raise AppError("Пространство с таким названием уже есть")
    space = Space(**data.model_dump())
    db.add(space)
    db.commit()
    logger.info("space created id=%s", space.id)
    return space
