from sqlalchemy.orm import Session

from app.errors import AppError, NotFound
from app.models import User


def get_or_404(db: Session, model, obj_id: int):
    obj = db.get(model, obj_id)
    if obj is None:
        raise NotFound(f"{model.__name__} {obj_id} не найден")
    return obj


def require_user(db: Session, user_id: int) -> None:
    if db.get(User, user_id) is None:
        raise AppError(f"Пользователь {user_id} не существует")
