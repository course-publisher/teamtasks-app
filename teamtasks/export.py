"""Export tasks to CSV for spreadsheets and reporting."""
import csv
from collections.abc import Iterable
from datetime import datetime
from typing import TextIO

from teamtasks.models import Task

FIELDS = ['id', 'title', 'status', 'priority', 'assignee_id', 'due_at', 'tags', 'completed_at']


def _status_label(task: Task) -> str:
    if task.completed_at is not None:
        return 'done'
    if task.due_at is not None and task.due_at <= datetime.now():
        return 'overdue'
    return 'open'


def task_to_row(task: Task) -> dict[str, str]:
    return {
        'id': str(task.id),
        'title': task.title,
        'status': _status_label(task),
        'priority': task.priority,
        'assignee_id': '' if task.assignee_id is None else str(task.assignee_id),
        'due_at': task.due_at.isoformat(sep=' ', timespec='minutes') if task.due_at else '',
        'tags': ';'.join(task.tags),
        'completed_at': task.completed_at.isoformat(sep=' ', timespec='minutes') if task.completed_at else ''
    }


def write_csv(tasks: Iterable[Task], out: TextIO) -> int:
    """Write tasks as CSV to an open text file. Returns the number of rows written."""
    writer = csv.DictWriter(out, fieldnames=FIELDS)
    writer.writeheader()
    count = 0
    for task in tasks:
        writer.writerow(task_to_row(task))
        count += 1
    return count
