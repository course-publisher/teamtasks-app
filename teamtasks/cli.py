"""Command-line interface: `uv run teamtasks --help`."""

import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Annotated

import typer

from teamtasks.config import database_path
from teamtasks.db import connect, init_db
from teamtasks.export import write_csv
from teamtasks.models import TaskCreate
from teamtasks.repository import members as members_repo
from teamtasks.repository import tasks as tasks_repo
from teamtasks.repository import teams as teams_repo
from teamtasks.seed import seed_database
from teamtasks.services.digest import build_digest, render_digest
from teamtasks.services.transitions import InvalidTransition, apply_status

app = typer.Typer(
    help="Manage your team's tasks from the terminal.", no_args_is_help=True
)


def _open_db() -> sqlite3.Connection:
    conn = connect()
    init_db(conn)
    return conn


@app.command("list")
def list_tasks(
    team: Annotated[int | None, typer.Option(help="Only show this team.")] = None,
    status: Annotated[
        str | None, typer.Option(help="todo, in_progress or done.")
    ] = None,
    assignee: Annotated[int | None, typer.Option(help="Member ID.")] = None,
    tag: Annotated[str | None, typer.Option(help="Only tasks with this tag.")] = None,
    limit: Annotated[int, typer.Option(help="Tasks per page.")] = 20,
    offset: Annotated[int, typer.Option(help="Where to start.")] = 0,
) -> None:
    """List tasks, one page at a time."""
    conn = _open_db()
    tasks, next_offset = tasks_repo.list_tasks(
        conn,
        team_id=team,
        status=status,
        assignee_id=assignee,
        tag=tag,
        limit=limit,
        offset=offset,
    )
    if not tasks:
        typer.echo("No tasks found.")
        return
    names = {member.id: member.name for member in members_repo.list_members(conn)}
    for task in tasks:
        due = f"{task.due_at:%Y-%m-%d %H:%M}" if task.due_at else "-"
        who = names.get(task.assignee_id, "-") if task.assignee_id else "-"
        typer.echo(
            f"{task.id:>4}  {task.display_status:<8}  {task.priority:<6}  "
            f"{due:<16}  {who:<16}  {task.title}"
        )
    if next_offset is not None:
        typer.echo(f"\nMore tasks: run again with --offset {next_offset}")


@app.command("add")
def add_task(
    title: str,
    team: Annotated[int, typer.Option(help="Team ID.")],
    assignee: Annotated[int | None, typer.Option(help="Member ID.")] = None,
    priority: Annotated[str, typer.Option(help="low, medium or high.")] = "medium",
    due: Annotated[
        datetime | None,
        typer.Option(
            help="Due date, in the assignee's local time.",
            formats=["%Y-%m-%d", "%Y-%m-%d %H:%M"],
        ),
    ] = None,
    tag: Annotated[
        list[str] | None, typer.Option(help="Tag; repeat for more than one.")
    ] = None,
) -> None:
    """Add a task."""
    conn = _open_db()
    if teams_repo.fetchTeam(conn, team) is None:
        typer.echo(f"Team {team} not found.", err=True)
        raise typer.Exit(code=1)
    if assignee is not None:
        member = members_repo.get_member(conn, assignee)
        if member is None or member.team_id != team:
            typer.echo(f"Member {assignee} is not in team {team}.", err=True)
            raise typer.Exit(code=1)
    task = tasks_repo.create_task(
        conn,
        TaskCreate(
            team_id=team,
            title=title,
            assignee_id=assignee,
            priority=priority,
            due_at=due,
            tags=tag or None,
        ),
    )
    typer.echo(f"Created task {task.id}: {task.title}")


@app.command("done")
def mark_done(task_id: int) -> None:
    """Mark a task as done."""
    conn = _open_db()
    task = tasks_repo.get_task(conn, task_id)
    if task is None:
        typer.echo(f"Task {task_id} not found.", err=True)
        raise typer.Exit(code=1)
    try:
        apply_status(conn, task, "done")
    except InvalidTransition as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from None
    typer.echo(f"Task {task_id} marked as done.")


@app.command("seed")
def seed() -> None:
    """Fill an empty database with demo data."""
    conn = _open_db()
    if teams_repo.list_teams(conn):
        typer.echo(
            "The database already has data. Run scripts/reset_db.sh to start again.",
            err=True,
        )
        raise typer.Exit(code=1)
    summary = seed_database(conn)
    typer.echo(
        f"Seeded {summary.teams} teams, {summary.members} members, "
        f"{summary.tasks} tasks and {summary.comments} comments "
        f"into {database_path()}"
    )


@app.command("export")
def export(
    output: Annotated[Path, typer.Option(help="CSV file to write.")] = Path(
        "tasks.csv"
    ),
    team: Annotated[int | None, typer.Option(help="Only export this team.")] = None,
) -> None:
    """Export tasks to a CSV file."""
    conn = _open_db()
    tasks = tasks_repo.all_tasks(conn, team_id=team)
    with output.open("w", newline="", encoding="utf-8") as out:
        count = write_csv(tasks, out)
    typer.echo(f"Exported {count} tasks to {output}")


@app.command("digest")
def digest(
    team: Annotated[int, typer.Option(help="Team ID.")],
    day: Annotated[
        datetime | None,
        typer.Option(help="Show the digest for this date.", formats=["%Y-%m-%d"]),
    ] = None,
) -> None:
    """Show what is overdue, due today and due tomorrow for a team."""
    conn = _open_db()
    result = build_digest(conn, team, today=day.date() if day else date.today())
    if result is None:
        typer.echo(f"Team {team} not found.", err=True)
        raise typer.Exit(code=1)
    typer.echo(render_digest(result), nl=False)


@app.command("serve")
def serve(
    host: Annotated[str, typer.Option(help="Interface to listen on.")] = "127.0.0.1",
    port: Annotated[int, typer.Option(help="Port to listen on.")] = 8000,
    reload: Annotated[bool, typer.Option(help="Reload when code changes.")] = False,
) -> None:
    """Run the API server."""
    import uvicorn

    uvicorn.run("teamtasks.api.app:app", host=host, port=port, reload=reload)
