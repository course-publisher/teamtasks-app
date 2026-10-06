"""The "due soon" digest: what a team needs to look at today and tomorrow."""

import sqlite3
from datetime import date, datetime, time, timedelta

from pydantic import BaseModel

from teamtasks.models import Task
from teamtasks.repository import members as members_repo
from teamtasks.repository import tasks as tasks_repo
from teamtasks.repository import teams as teams_repo

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


class DigestEntry(BaseModel):
    task_id: int
    title: str
    assignee: str | None
    priority: str
    due_at: datetime


class Digest(BaseModel):
    team_id: int
    team_name: str
    day: date
    overdue: list[DigestEntry]
    due_today: list[DigestEntry]
    due_tomorrow: list[DigestEntry]


def tasks_due_on(tasks: list[Task], day: date) -> list[Task]:
    """Open tasks due at some point on the given day."""
    start = datetime.combine(day, time.min)
    end = start + timedelta(days=1)
    return [
        task
        for task in tasks
        if task.status != "done"
        and task.due_at is not None
        and start < task.due_at < end
    ]


def _entries(tasks: list[Task], names: dict[int, str]) -> list[DigestEntry]:
    ordered = sorted(
        tasks, key=lambda task: (task.due_at, PRIORITY_ORDER[task.priority])
    )
    return [
        DigestEntry(
            task_id=task.id,
            title=task.title,
            assignee=names.get(task.assignee_id) if task.assignee_id else None,
            priority=task.priority,
            due_at=task.due_at,
        )
        for task in ordered
    ]


def build_digest(
    conn: sqlite3.Connection, team_id: int, today: date | None = None
) -> Digest | None:
    """Build the digest for a team, or return None if the team doesn't exist."""
    team = teams_repo.fetchTeam(conn, team_id)
    if team is None:
        return None

    today = today or date.today()
    tasks = tasks_repo.all_tasks(conn, team_id=team_id)
    names = {m.id: m.name for m in members_repo.list_members(conn, team_id=team_id)}
    start_of_today = datetime.combine(today, time.min)

    overdue = [task for task in tasks if task.is_overdue(now=start_of_today)]
    return Digest(
        team_id=team.id,
        team_name=team.name,
        day=today,
        overdue=_entries(overdue, names),
        due_today=_entries(tasks_due_on(tasks, today), names),
        due_tomorrow=_entries(tasks_due_on(tasks, today + timedelta(days=1)), names),
    )


def render_digest(digest: Digest) -> str:
    """Format a digest as plain text for the terminal or an email."""
    lines = [f"Digest for {digest.team_name} on {digest.day:%A %d %B %Y}", ""]
    sections = [
        ("Overdue", digest.overdue),
        ("Due today", digest.due_today),
        ("Due tomorrow", digest.due_tomorrow),
    ]
    for heading, entries in sections:
        lines.append(f"{heading} ({len(entries)})")
        if not entries:
            lines.append("  Nothing here.")
        for entry in entries:
            who = entry.assignee or "unassigned"
            lines.append(
                f"  #{entry.task_id} {entry.title} ({who}, {entry.priority},"
                f" due {entry.due_at:%d %b %H:%M})"
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
