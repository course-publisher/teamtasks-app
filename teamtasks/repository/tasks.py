"""Data access for tasks."""

import json
import sqlite3
from datetime import datetime
from typing import Any

from teamtasks.db import utcnow
from teamtasks.models import Task, TaskCreate

UPDATABLE_FIELDS = {
    "title",
    "description",
    "assignee_id",
    "priority",
    "status",
    "due_at",
    "tags",
    "completed_at",
}


def _to_task(row: sqlite3.Row) -> Task:
    return Task(
        id=row["id"],
        team_id=row["team_id"],
        title=row["title"],
        description=row["description"],
        assignee_id=row["assignee_id"],
        priority=row["priority"],
        status=row["status"],
        due_at=row["due_at"],
        tags=json.loads(row["tags"]) if row["tags"] is not None else None,
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        completed_at=row["completed_at"],
    )


def create_task(conn: sqlite3.Connection, data: TaskCreate) -> Task:
    now = utcnow().isoformat()
    cur = conn.execute(
        """
        INSERT INTO tasks (
            team_id, title, description, assignee_id, priority, status,
            due_at, tags, created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, 'todo', ?, ?, ?, ?)
        """,
        (
            data.team_id,
            data.title,
            data.description,
            data.assignee_id,
            data.priority,
            data.due_at.isoformat() if data.due_at else None,
            json.dumps(data.tags) if data.tags is not None else None,
            now,
            now,
        ),
    )
    conn.commit()
    return get_task(conn, cur.lastrowid)


def get_task(conn: sqlite3.Connection, task_id: int) -> Task | None:
    row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    return _to_task(row) if row else None


def list_tasks(
    conn: sqlite3.Connection,
    *,
    team_id: int | None = None,
    status: str | None = None,
    assignee_id: int | None = None,
    tag: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Task], int | None]:
    """Return one page of tasks and the offset of the next page, if there is one."""
    clauses: list[str] = []
    params: list[Any] = []
    if team_id is not None:
        clauses.append("team_id = ?")
        params.append(team_id)
    if status is not None:
        clauses.append("status = ?")
        params.append(status)
    if assignee_id is not None:
        clauses.append("assignee_id = ?")
        params.append(assignee_id)
    if tag is not None:
        clauses.append(
            "EXISTS (SELECT 1 FROM json_each(tasks.tags) WHERE json_each.value = ?)"
        )
        params.append(tag)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    # Fetch one extra row so we know whether there is another page.
    rows = conn.execute(
        f"SELECT * FROM tasks {where} ORDER BY id LIMIT ? OFFSET ?",
        (*params, limit + 1, offset),
    ).fetchall()
    has_more = len(rows) > limit
    tasks = [_to_task(row) for row in rows[:limit]]
    next_offset = offset + limit + 1 if has_more else None
    return tasks, next_offset


def all_tasks(conn: sqlite3.Connection, team_id: int | None = None) -> list[Task]:
    """Return every task, optionally for one team, without paging."""
    if team_id is None:
        rows = conn.execute("SELECT * FROM tasks ORDER BY id").fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM tasks WHERE team_id = ? ORDER BY id", (team_id,)
        ).fetchall()
    return [_to_task(row) for row in rows]


def update_task(
    conn: sqlite3.Connection, task_id: int, fields: dict[str, Any]
) -> Task | None:
    values: dict[str, Any] = {}
    for key, value in fields.items():
        if key not in UPDATABLE_FIELDS:
            raise ValueError(f"cannot update field {key!r}")
        if key == "tags":
            value = json.dumps(value) if value is not None else None
        elif isinstance(value, datetime):
            value = value.isoformat()
        values[key] = value
    values["updated_at"] = utcnow().isoformat()

    assignments = ", ".join(f"{key} = ?" for key in values)
    conn.execute(
        f"UPDATE tasks SET {assignments} WHERE id = ?", (*values.values(), task_id)
    )
    conn.commit()
    return get_task(conn, task_id)


def delete_task(conn: sqlite3.Connection, task_id: int) -> bool:
    cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    return cur.rowcount > 0
