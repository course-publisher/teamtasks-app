import pytest
from typer.testing import CliRunner

from teamtasks.cli import app
from teamtasks.repository import tasks as tasks_repo

runner = CliRunner()


@pytest.fixture
def team_id(team):
    return team.id


def test_add_task(conn, team_id):
    result = runner.invoke(app, ["add", "Write the docs", "--team", str(team_id)])

    assert result.exit_code == 0
    assert "Created task" in result.output
    tasks, _ = tasks_repo.list_tasks(conn)
    assert [task.title for task in tasks] == ["Write the docs"]


def test_add_task_with_due_date_and_tags(conn, team_id):
    result = runner.invoke(
        app,
        [
            "add",
            "Ship it",
            "--team",
            str(team_id),
            "--due",
            "2026-05-01 17:00",
            "--tag",
            "ops",
            "--tag",
            "release",
        ],
    )

    assert result.exit_code == 0
    task = tasks_repo.list_tasks(conn)[0][0]
    assert task.due_at.hour == 17
    assert task.tags == ["ops", "release"]


def test_list_shows_tasks(make_task):
    make_task(title="Write the docs")
    make_task(title="Fix the build")

    result = runner.invoke(app, ["list"])

    assert result.exit_code == 0
    assert "Write the docs" in result.output
    assert "Fix the build" in result.output


def test_list_with_no_tasks(conn):
    result = runner.invoke(app, ["list"])

    assert result.exit_code == 0
    assert "No tasks found." in result.output


def test_done_marks_task_as_done(conn, make_task):
    task = make_task()

    result = runner.invoke(app, ["done", str(task.id)])

    assert result.exit_code == 0
    assert tasks_repo.get_task(conn, task.id).status == "done"


def test_done_with_unknown_task(conn):
    result = runner.invoke(app, ["done", "999"])

    assert result.exit_code == 1


def test_add_task_with_unknown_team(conn):
    result = runner.invoke(app, ["add", "Write the docs", "--team", "999"])

    assert result.exit_code == 1
