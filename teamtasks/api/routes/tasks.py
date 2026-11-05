"""Task endpoints."""

import sqlite3
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from teamtasks.api.deps import DB
from teamtasks.models import Status, Task, TaskCreate, TaskPage, TaskUpdate
from teamtasks.repository import members as members_repo
from teamtasks.repository import tasks as tasks_repo
from teamtasks.repository import teams as teams_repo
from teamtasks.services.transitions import InvalidTransition, apply_status, transition

router = APIRouter(prefix="/tasks", tags=["tasks"])


def _check_assignee(
    db: sqlite3.Connection, team_id: int, assignee_id: int | None
) -> None:
    if assignee_id is None:
        return
    member = members_repo.get_member(db, assignee_id)
    if member is None or member.team_id != team_id:
        raise HTTPException(
            status_code=422, detail="Assignee must be a member of the task's team"
        )


@router.post("", response_model=Task, status_code=201)
def create_task(data: TaskCreate, db: DB) -> Task:
    if teams_repo.fetchTeam(db, data.team_id) is None:
        raise HTTPException(status_code=404, detail="Team not found")
    _check_assignee(db, data.team_id, data.assignee_id)
    return tasks_repo.create_task(db, data)


@router.get("", response_model=TaskPage)
def list_tasks(
    db: DB,
    team_id: int | None = None,
    status: Status | None = None,
    assignee_id: int | None = None,
    tag: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TaskPage:
    items, next_offset = tasks_repo.list_tasks(
        db,
        team_id=team_id,
        status=status,
        assignee_id=assignee_id,
        tag=tag,
        limit=limit,
        offset=offset,
    )
    return TaskPage(items=items, next_offset=next_offset)


@router.get("/{task_id}", response_model=None)
def get_task(task_id: int, db: DB) -> Task | dict[str, str]:
    task = tasks_repo.get_task(db, task_id)
    if task is None:
        return {"error": "Task not found"}
    return task


@router.patch("/{task_id}", response_model=Task)
def update_task(task_id: int, data: TaskUpdate, db: DB) -> Task:
    task = tasks_repo.get_task(db, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    fields = data.model_dump(exclude_unset=True)
    if "assignee_id" in fields:
        _check_assignee(db, task.team_id, fields["assignee_id"])
    new_status = fields.pop("status", None)
    if new_status is not None:
        try:
            fields |= transition(task, new_status)
        except InvalidTransition as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from None
    if not fields:
        return task
    return tasks_repo.update_task(db, task_id, fields)


@router.post("/{task_id}/complete", response_model=Task)
def complete_task(task_id: int, db: DB) -> Task:
    task = tasks_repo.get_task(db, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return apply_status(db, task, "done")


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, db: DB) -> None:
    if not tasks_repo.delete_task(db, task_id):
        raise HTTPException(status_code=404, detail="Task not found")
