from datetime import datetime

import pytest

from teamtasks.services.transitions import InvalidTransition, apply_status, transition

NOW = datetime(2026, 6, 1, 12, 0)


def test_todo_to_in_progress(make_task):
    task = make_task()

    assert transition(task, "in_progress") == {"status": "in_progress"}


def test_completing_sets_completed_at(make_task):
    task = make_task()

    updates = transition(task, "done", now=NOW)

    assert updates == {"status": "done", "completed_at": NOW}


def test_reopening_clears_completed_at(make_task, conn):
    task = apply_status(conn, make_task(), "done", now=NOW)

    updates = transition(task, "todo")

    assert updates == {"status": "todo", "completed_at": None}


def test_same_status_is_a_no_op(make_task):
    assert transition(make_task(), "todo") == {}


def test_done_to_in_progress_is_not_allowed(make_task, conn):
    task = apply_status(conn, make_task(), "done", now=NOW)

    with pytest.raises(InvalidTransition):
        transition(task, "in_progress")


def test_apply_status_saves_the_change(make_task, conn):
    task = make_task()

    saved = apply_status(conn, task, "done", now=NOW)

    assert saved.status == "done"
    assert saved.completed_at == NOW
