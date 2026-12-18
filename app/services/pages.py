import logging

from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import Page, Space
from app.producer import send_event
from app.repositories import repo
from app.services.common import get_or_404, require_user

logger = logging.getLogger(__name__)

TRANSITIONS = {
    "draft": {"published", "archived"},
    "published": {"draft", "archived"},
    "archived": {"draft"},
}


def check_transition(old: str, new: str) -> None:
    if new not in TRANSITIONS.get(old, set()):
        raise AppError(f"Переход {old} -> {new} запрещён")


def list_by_space(db: Session, space_id: int, status: str | None):
    get_or_404(db, Space, space_id)
    return repo.list_pages(db, space_id, status)


def create(db: Session, data):
    if db.get(Space, data.space_id) is None:
        raise AppError(f"Пространство {data.space_id} не существует")
    require_user(db, data.author_id)
    if data.parent_id:
        parent = db.get(Page, data.parent_id)
        if parent is None or parent.space_id != data.space_id:
            raise AppError("Родительская страница должна существовать в том же пространстве")
    page = Page(**data.model_dump())
    db.add(page)
    db.commit()
    send_event(page, "page_created")
    logger.info("Создана страница №%s", page.id)
    return page


def get(db: Session, page_id: int):
    page = get_or_404(db, Page, page_id)
    send_event(page, "page_viewed")
    return page


def change_status(db: Session, page_id: int, status: str):
    # Блокируем запись, пока меняем статус. Второй запрос подождёт.
    page = db.get(Page, page_id, with_for_update=True) or get_or_404(db, Page, page_id)
    check_transition(page.status, status)
    page.status = status
    db.commit()
    db.refresh(page)
    send_event(page, "page_status_changed")
    logger.info("У страницы №%s новый статус — %s", page_id, status)
    return page
