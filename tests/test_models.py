from datetime import datetime, timedelta

import pytest
from pydantic import ValidationError

from teamtasks.models import MemberCreate, TaskCreate
from teamtasks.services.transitions import apply_status

NOW = datetime(2026, 6, 1, 12, 0)


def test_task_without_due_date_is_never_overdue(make_task):
    assert make_task().is_overdue(now=NOW) is False


def test_task_past_due_date_is_overdue(make_task):
    task = make_task(due_at=NOW - timedelta(hours=1))

    assert task.is_overdue(now=NOW) is True


def test_task_before_due_date_is_not_overdue(make_task):
    task = make_task(due_at=NOW + timedelta(hours=1))

    assert task.is_overdue(now=NOW) is False


def test_done_task_is_not_overdue(make_task, conn):
    task = apply_status(conn, make_task(due_at=NOW - timedelta(days=1)), "done")

    assert task.is_overdue(now=NOW) is False


def test_display_status(make_task):
    assert make_task(due_at=datetime(2000, 1, 1)).display_status == "overdue"
    assert make_task(due_at=datetime(2999, 1, 1)).display_status == "open"


def test_member_timezone_must_be_known():
    with pytest.raises(ValidationError):
        MemberCreate(team_id=1, name="Jo", email="jo@example.com", timezone="Mars/Base")


def test_member_timezone_accepts_iana_names():
    member = MemberCreate(
        team_id=1, name="Jo", email="jo@example.com", timezone="Asia/Tokyo"
    )

    assert member.timezone == "Asia/Tokyo"


def test_due_at_must_not_have_an_offset():
    with pytest.raises(ValidationError):
        TaskCreate(team_id=1, title="Ship it", due_at="2026-05-01T17:00:00+02:00")
