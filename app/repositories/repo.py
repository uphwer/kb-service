from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models import Space, User


def list_users(db: Session):
    return db.scalars(select(User).order_by(User.id)).all()


def list_spaces(db: Session):
    return db.scalars(select(Space).order_by(Space.id)).all()


def list_pages(db: Session, space_id: int, status: str | None):
    # Явный SQL (§4.5 ТЗ), использует индекс ix_pages_space_status
    sql = "SELECT * FROM pages WHERE space_id = :space_id"
    params = {"space_id": space_id}
    if status:
        sql += " AND status = :status"
        params["status"] = status
    return db.execute(text(sql + " ORDER BY id"), params).mappings().all()
