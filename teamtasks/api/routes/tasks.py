"""Task endpoints."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from teamtasks.api.deps import DB
from teamtasks.models import Status, Task, TaskCreate, TaskPage, TaskUpdate
from teamtasks.repository import tasks as tasks_repo
from teamtasks.repository import teams as teams_repo
from teamtasks.services.transitions import InvalidTransition, apply_status

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("", response_model=Task, status_code=201)
def create_task(data: TaskCreate, db: DB) -> Task:
    if teams_repo.fetchTeam(db, data.team_id) is None:
        raise HTTPException(status_code=404, detail="Team not found")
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
    new_status = fields.pop("status", None)
    if fields:
        task = tasks_repo.update_task(db, task_id, fields)
    if new_status is not None:
        try:
            task = apply_status(db, task, new_status)
        except InvalidTransition as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from None
    return task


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
