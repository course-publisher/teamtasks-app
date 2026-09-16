"""Rules for moving a task between statuses."""

import sqlite3
from datetime import datetime
from typing import Any

from teamtasks.db import utcnow
from teamtasks.models import Status, Task
from teamtasks.repository import tasks as tasks_repo

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "todo": {"in_progress", "done"},
    "in_progress": {"todo", "done"},
    "done": {"todo"},
}


class InvalidTransition(ValueError):
    """Raised when a task can't move from its current status to the new one."""

    def __init__(self, current: str, new: str) -> None:
        super().__init__(f"cannot move a task from {current!r} to {new!r}")
        self.current = current
        self.new = new


def transition(
    task: Task, new_status: Status, now: datetime | None = None
) -> dict[str, Any]:
    """Return the field updates needed to move a task to a new status.

    Returns an empty dict if the task already has that status.
    """
    if new_status == task.status:
        return {}
    if new_status not in ALLOWED_TRANSITIONS[task.status]:
        raise InvalidTransition(task.status, new_status)

    updates: dict[str, Any] = {"status": new_status}
    if new_status == "done":
        updates["completed_at"] = now or utcnow()
    elif task.status == "done":
        updates["completed_at"] = None
    return updates


def apply_status(
    conn: sqlite3.Connection,
    task: Task,
    new_status: Status,
    now: datetime | None = None,
) -> Task:
    """Move a task to a new status and save it."""
    updates = transition(task, new_status, now)
    if not updates:
        return task
    return tasks_repo.update_task(conn, task.id, updates)
