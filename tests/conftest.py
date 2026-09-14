import pytest
from fastapi.testclient import TestClient

from teamtasks.api.app import create_app
from teamtasks.db import connect, init_db
from teamtasks.models import MemberCreate, TaskCreate, TeamCreate
from teamtasks.repository import members as members_repo
from teamtasks.repository import tasks as tasks_repo
from teamtasks.repository import teams as teams_repo


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "teamtasks-test.db"
    monkeypatch.setenv("TEAMTASKS_DB", str(path))
    return path


@pytest.fixture
def conn(db_path):
    connection = connect(db_path)
    init_db(connection)
    yield connection
    connection.close()


@pytest.fixture
def client(db_path):
    with TestClient(create_app()) as test_client:
        yield test_client


@pytest.fixture
def team(conn):
    return teams_repo.create_team(conn, TeamCreate(name="Platform"))


@pytest.fixture
def member(conn, team):
    return members_repo.create_member(
        conn,
        MemberCreate(team_id=team.id, name="Alex Example", email="alex@example.com"),
    )


@pytest.fixture
def make_task(conn, team):
    def _make_task(**overrides):
        data = {"team_id": team.id, "title": "Write the docs"} | overrides
        return tasks_repo.create_task(conn, TaskCreate(**data))

    return _make_task
