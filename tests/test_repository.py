from datetime import datetime

import pytest

from teamtasks.models import CommentCreate, MemberCreate, TeamCreate
from teamtasks.repository import comments as comments_repo
from teamtasks.repository import members as members_repo
from teamtasks.repository import tasks as tasks_repo
from teamtasks.repository import teams as teams_repo


def test_create_team_returns_saved_team(conn):
    team = teams_repo.create_team(conn, TeamCreate(name="Mobile"))

    assert team.id is not None
    assert team.name == "Mobile"
    assert teams_repo.fetchTeam(conn, team.id) == team


def test_list_teams_is_sorted_by_name(conn):
    for name in ["Platform", "Data", "Mobile"]:
        teams_repo.create_team(conn, TeamCreate(name=name))

    names = [team.name for team in teams_repo.list_teams(conn)]

    assert names == ["Data", "Mobile", "Platform"]


def test_delete_team_removes_it(conn, team):
    assert teams_repo.delete_team(conn, team.id) is True
    assert teams_repo.fetchTeam(conn, team.id) is None


def test_create_member_defaults_to_utc(conn, team):
    member = members_repo.create_member(
        conn, MemberCreate(team_id=team.id, name="Sam", email="sam@example.com")
    )

    assert member.timezone == "UTC"
    assert members_repo.get_member(conn, member.id) == member


def test_list_members_filters_by_team(conn, team, member):
    other = teams_repo.create_team(conn, TeamCreate(name="Other"))
    members_repo.create_member(
        conn, MemberCreate(team_id=other.id, name="Jo", email="jo@example.com")
    )

    members = members_repo.list_members(conn, team_id=team.id)

    assert [m.email for m in members] == ["alex@example.com"]


def test_create_task_sets_defaults(make_task):
    task = make_task()

    assert task.status == "todo"
    assert task.priority == "medium"
    assert task.completed_at is None
    assert task.created_at == task.updated_at


def test_task_tags_round_trip(make_task, conn):
    task = make_task(tags=["backend", "docs"])

    assert tasks_repo.get_task(conn, task.id).tags == ["backend", "docs"]


def test_task_due_at_round_trip(make_task, conn):
    due = datetime(2026, 3, 14, 17, 30)
    task = make_task(due_at=due)

    assert tasks_repo.get_task(conn, task.id).due_at == due


def test_list_tasks_filters_by_assignee(make_task, conn, member):
    mine = make_task(assignee_id=member.id)
    make_task()

    tasks, _ = tasks_repo.list_tasks(conn, assignee_id=member.id)

    assert [task.id for task in tasks] == [mine.id]


def test_list_tasks_filters_by_tag(make_task, conn):
    tagged = make_task(tags=["ops"])
    make_task(tags=["docs"])

    tasks, _ = tasks_repo.list_tasks(conn, tag="ops")

    assert [task.id for task in tasks] == [tagged.id]


def test_list_tasks_returns_no_next_offset_when_everything_fits(make_task, conn):
    for _ in range(3):
        make_task()

    tasks, next_offset = tasks_repo.list_tasks(conn, limit=10)

    assert len(tasks) == 3
    assert next_offset is None


def test_list_tasks_limits_page_size(make_task, conn):
    for _ in range(5):
        make_task()

    tasks, next_offset = tasks_repo.list_tasks(conn, limit=2)

    assert len(tasks) == 2
    assert next_offset is not None


def test_update_task_changes_fields(make_task, conn):
    task = make_task()

    updated = tasks_repo.update_task(conn, task.id, {"title": "New title"})

    assert updated.title == "New title"


def test_update_task_rejects_unknown_fields(make_task, conn):
    task = make_task()

    with pytest.raises(ValueError):
        tasks_repo.update_task(conn, task.id, {"id": 99})


def test_delete_task(make_task, conn):
    task = make_task()

    assert tasks_repo.delete_task(conn, task.id) is True
    assert tasks_repo.get_task(conn, task.id) is None


def test_comments_are_listed_oldest_first(make_task, conn, member):
    task = make_task()
    for body in ["first", "second"]:
        comments_repo.add_comment(
            conn, task.id, CommentCreate(author_id=member.id, body=body)
        )

    comments = comments_repo.list_comments(conn, task.id)

    assert [c.body for c in comments] == ["first", "second"]


def test_rename_team(conn, team):
    renamed = teams_repo.rename_team(conn, team.id, "Infrastructure")

    assert renamed.name == "Infrastructure"


def test_update_member(conn, member):
    updated = members_repo.update_member(conn, member.id, {"name": "Alex B."})

    assert updated.name == "Alex B."
    assert updated.email == member.email


def test_update_and_delete_comment(make_task, conn):
    task = make_task()
    comment = comments_repo.add_comment(conn, task.id, CommentCreate(body="Draft"))

    assert comments_repo.update_comment(conn, comment.id, "Final").body == "Final"
    assert comments_repo.delete_comment(conn, comment.id) is True
    assert comments_repo.get_comment(conn, comment.id) is None
