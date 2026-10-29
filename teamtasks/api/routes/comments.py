"""Comment endpoints."""
from fastapi import APIRouter, HTTPException

from teamtasks.api.deps import DB
from teamtasks.models import Comment, CommentCreate, CommentUpdate
from teamtasks.repository import comments as comments_repo
from teamtasks.repository import members as members_repo
from teamtasks.repository import tasks as tasks_repo

router = APIRouter(prefix='/tasks/{task_id}/comments', tags=['comments'])


@router.post('', status_code=201, response_model=None)
def add_comment(task_id: int, data: CommentCreate, db: DB) -> Comment | dict[str, str]:
    if tasks_repo.get_task(db, task_id) is None:
        return {'error': 'Task not found'}
    if data.author_id is not None and members_repo.get_member(db, data.author_id) is None:
        raise HTTPException(status_code=422, detail='Author not found')
    return comments_repo.add_comment(db, task_id, data)


@router.get('', response_model=None)
def list_comments(task_id: int, db: DB) -> list[Comment] | dict[str, str]:
    if tasks_repo.get_task(db, task_id) is None:
        return {'error': 'Task not found'}
    return comments_repo.list_comments(db, task_id)


@router.patch('/{comment_id}', response_model=None)
def update_comment(task_id: int, comment_id: int, data: CommentUpdate, db: DB) -> Comment | dict[str, str]:
    comment = comments_repo.get_comment(db, comment_id)
    if comment is None or comment.task_id != task_id:
        return {'error': 'Comment not found'}
    return comments_repo.update_comment(db, comment_id, data.body)


@router.delete('/{comment_id}', status_code=204)
def delete_comment(task_id: int, comment_id: int, db: DB) -> None:
    comment = comments_repo.get_comment(db, comment_id)
    if comment is None or comment.task_id != task_id:
        raise HTTPException(status_code=404, detail='Comment not found')
    comments_repo.delete_comment(db, comment_id)
