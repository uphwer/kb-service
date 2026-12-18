from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Status = Literal["draft", "published", "archived"]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Id = Annotated[int, Field(gt=0, le=2_147_483_647)]


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class UserOut(Out):
    id: int
    username: str
    email: str


class SpaceCreate(BaseModel):
    name: Name
    description: str = ""
    owner_id: Id


class SpaceOut(Out):
    id: int
    name: str
    description: str
    owner_id: int
    created_at: datetime


class PageCreate(BaseModel):
    space_id: Id
    author_id: Id
    title: Title
    content: str = ""
    parent_id: Id | None = None


class StatusUpdate(BaseModel):
    status: Status


class PageOut(Out):
    id: int
    space_id: int
    parent_id: int | None
    author_id: int
    title: str
    content: str
    status: Status
    created_at: datetime
    updated_at: datetime
