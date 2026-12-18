"""Optional bridge for routes missing from main at 60416f5."""
import logging
import os
from datetime import datetime
from pathlib import Path

import httpx
from fastapi import Depends, FastAPI
from pydantic import BaseModel, Field
from sqlalchemy import ForeignKey, func, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.db import engine, get_db
from app.errors import AppError
from app.main import app as original, handle_app_error
from app.models import Base, Page
from app.schemas import Id, Out, PageOut, Title
from app.services.common import get_or_404, require_user

app = FastAPI(title="Дополнения Г", docs_url="/g-docs",
              openapi_url="/g-openapi.json", redoc_url=None)
app.add_exception_handler(AppError, handle_app_error)
log = logging.getLogger(__name__)


class Comment(Base):
    __tablename__ = "comments"
    id: Mapped[int] = mapped_column(primary_key=True)
    page_id: Mapped[int] = mapped_column(ForeignKey("pages.id", ondelete="CASCADE"), index=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    content: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class NewComment(BaseModel):
    page_id: Id
    author_id: Id
    content: str = Field(min_length=1, max_length=10000, pattern=r"\S")


class CommentOut(Out):
    id: int
    page_id: int
    author_id: int
    content: str
    created_at: datetime


class Edit(BaseModel):
    title: Title
    content: str


@app.put("/pages/{page_id}", response_model=PageOut)
def edit(page_id: int, data: Edit, db: Session = Depends(get_db)):
    page = get_or_404(db, Page, page_id)
    page.title, page.content = data.title, data.content
    db.commit()
    db.refresh(page)
    return page


@app.get("/comments", response_model=list[CommentOut])
def comments(page_id: int, db: Session = Depends(get_db)):
    get_or_404(db, Page, page_id)
    return db.scalars(select(Comment).where(Comment.page_id == page_id).order_by(Comment.id)).all()


@app.post("/comments", response_model=CommentOut, status_code=201)
def add_comment(data: NewComment, db: Session = Depends(get_db)):
    get_or_404(db, Page, data.page_id)
    require_user(db, data.author_id)
    comment = Comment(**data.model_dump())
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


def clickhouse(sql):
    host = os.getenv("CLICKHOUSE_HOST", "clickhouse")
    port = os.getenv("CLICKHOUSE_PORT", "8123")
    result = httpx.post(
        f"http://{host}:{port}/",
        params={"database": os.getenv("CLICKHOUSE_DB", "kb")},
        auth=(os.getenv("CLICKHOUSE_USER", "kb"), os.getenv("CLICKHOUSE_PASSWORD", "kb")),
        content=sql.encode(), timeout=10,
    )
    result.raise_for_status()
    return result


@app.get("/analytics/summary")
def summary(db: Session = Depends(get_db)):
    messages = []
    try:
        stats = clickhouse("""
            SELECT space_id, day, pages_count, published_count, comments_count
            FROM space_daily_stats FINAL WHERE pages_count > 0 OR comments_count > 0
            ORDER BY day DESC, space_id FORMAT JSON
        """).json()["data"]
    except httpx.HTTPError:
        log.warning("Daily statistics unavailable", exc_info=True)
        stats = []
        messages.append("Витрина ClickHouse недоступна.")
    try:
        days = clickhouse("""
            SELECT toDate(timestamp, 'UTC') AS day, count() AS count
            FROM page_events WHERE event_type = 'page_created'
            GROUP BY day ORDER BY day DESC FORMAT JSON
        """).json()["data"]
        top = clickhouse("""
            SELECT page_id, count() AS views FROM page_events
            WHERE event_type = 'page_viewed' GROUP BY page_id
            ORDER BY views DESC, page_id LIMIT 10 FORMAT JSON
        """).json()["data"]
        titles = dict(db.execute(select(Page.id, Page.title).where(
            Page.id.in_([int(r["page_id"]) for r in top]))).all())
        for row in top:
            row["title"] = titles.get(int(row["page_id"]))
    except httpx.HTTPError:
        day = func.date(Page.created_at)
        days = [{"day": d, "count": n} for d, n in db.execute(
            select(day, func.count()).group_by(day).order_by(day.desc()))]
        top = []
        messages.append("События недоступны. Создание страниц показано по PostgreSQL, просмотры отсутствуют.")
    return dict(pages_by_day=days, top_pages=top, space_daily_stats=stats,
                notice=" ".join(messages))


app.mount("/", original)

if __name__ == "__main__":
    Comment.__table__.create(engine, checkfirst=True)
    ddl = Path(__file__).resolve().parents[1] / "docker/clickhouse/space_daily_stats.sql"
    clickhouse(ddl.read_text(encoding="utf-8"))
