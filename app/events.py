"""Что отправляем в Kafka, когда со страницей что-то произошло."""

from datetime import UTC, datetime
from typing import Annotated, Literal, Protocol

from pydantic import AwareDatetime, BaseModel, Field

Id = Annotated[int, Field(gt=0, le=2_147_483_647)]
Status = Literal["draft", "published", "archived"]

Action = Literal["page_created", "page_viewed", "page_status_changed"]


class Page(Protocol):
    """Для отправки события достаточно этих четырёх полей страницы."""

    id: int
    space_id: int
    author_id: int
    status: str


class PageEvent(BaseModel):
    event_type: Action
    page_id: Id
    space_id: Id
    author_id: Id
    status: Status
    timestamp: AwareDatetime


def make_event(page: Page, action: Action) -> PageEvent:
    return PageEvent(
        event_type=action,
        page_id=page.id,
        space_id=page.space_id,
        author_id=page.author_id,
        status=page.status,
        timestamp=datetime.now(UTC),
    )
