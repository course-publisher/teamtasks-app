"""Pydantic models shared by the API, repositories and CLI."""

from datetime import UTC, datetime
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, Field, computed_field, field_validator

Priority = Literal["low", "medium", "high"]
Status = Literal["todo", "in_progress", "done"]


def _not_null(value: object) -> object:
    if value is None:
        raise ValueError("may not be null")
    return value


def _known_timezone(value: str | None) -> str | None:
    if value is None:
        return value
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"unknown timezone: {value}") from exc
    return value


class TeamCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class TeamUpdate(TeamCreate):
    pass


class Team(TeamCreate):
    id: int
    created_at: datetime


class MemberCreate(BaseModel):
    team_id: int
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=254)
    timezone: str = Field(
        default="UTC",
        description="IANA timezone name, for example Europe/London.",
    )

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value: str) -> str:
        return _known_timezone(value)


class MemberUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    email: str | None = Field(default=None, min_length=3, max_length=254)
    timezone: str | None = None

    @field_validator("name", "email", "timezone")
    @classmethod
    def check_not_null(cls, value: str | None) -> str | None:
        return _not_null(value)

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value: str | None) -> str | None:
        return _known_timezone(value)


class Member(MemberCreate):
    id: int
    created_at: datetime


class TaskCreate(BaseModel):
    team_id: int
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    assignee_id: int | None = None
    priority: Priority = "medium"
    due_at: datetime | None = Field(
        default=None,
        description="When the task is due, in the assignee's local time.",
    )
    tags: list[str] | None = None

    @field_validator("due_at")
    @classmethod
    def check_due_at_has_no_offset(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is not None:
            raise ValueError("due_at must be a local time without a timezone offset")
        return value


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    assignee_id: int | None = None
    priority: Priority | None = None
    status: Status | None = None
    due_at: datetime | None = None
    tags: list[str] | None = None

    @field_validator("title", "description", "priority", "status")
    @classmethod
    def check_not_null(cls, value: str | None) -> str | None:
        return _not_null(value)

    @field_validator("due_at")
    @classmethod
    def check_due_at_has_no_offset(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is not None:
            raise ValueError("due_at must be a local time without a timezone offset")
        return value


class Task(BaseModel):
    id: int
    team_id: int
    title: str
    description: str = ""
    assignee_id: int | None = None
    priority: Priority = "medium"
    status: Status = "todo"
    due_at: datetime | None = None
    tags: list[str] | None = None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None

    def is_overdue(self, now: datetime | None = None) -> bool:
        """Return True if the task has passed its due date and isn't done."""
        if self.due_at is None or self.status == "done":
            return False
        if now is None:
            now = datetime.now(UTC).replace(tzinfo=None)
        return self.due_at < now

    @computed_field
    @property
    def display_status(self) -> str:
        """The status shown to users: "open", "overdue" or "done"."""
        if self.status == "done":
            return "done"
        if self.is_overdue():
            return "overdue"
        return "open"


class TaskPage(BaseModel):
    items: list[Task]
    next_offset: int | None = None


class CommentCreate(BaseModel):
    author_id: int | None = None
    body: str = Field(min_length=1)


class CommentUpdate(BaseModel):
    body: str = Field(min_length=1)


class Comment(CommentCreate):
    id: int
    task_id: int
    created_at: datetime
