import pytest


@pytest.fixture
def team_id(client):
    return client.post("/teams", json={"name": "Platform"}).json()["id"]


@pytest.fixture
def create_task(client, team_id):
    def _create_task(**overrides):
        body = {"team_id": team_id, "title": "Write the docs"} | overrides
        response = client.post("/tasks", json=body)
        assert response.status_code == 201
        return response.json()

    return _create_task


def test_create_task(create_task):
    task = create_task(priority="high", tags=["docs"])

    assert task["status"] == "todo"
    assert task["priority"] == "high"
    assert task["tags"] == ["docs"]


def test_create_task_for_missing_team_is_404(client):
    response = client.post("/tasks", json={"team_id": 999, "title": "Nope"})

    assert response.status_code == 404


def test_title_is_required(client, team_id):
    response = client.post("/tasks", json={"team_id": team_id, "title": ""})

    assert response.status_code == 422


def test_get_task(client, create_task):
    task = create_task()

    response = client.get(f"/tasks/{task['id']}")

    assert response.status_code == 200
    assert response.json()["title"] == "Write the docs"


def test_list_tasks_filters_by_status(client, create_task):
    create_task(title="One")
    create_task(title="Two")

    response = client.get("/tasks", params={"status": "todo"})

    assert response.status_code == 200
    assert [t["title"] for t in response.json()["items"]] == ["One", "Two"]


def test_list_tasks_respects_limit(client, create_task):
    for i in range(3):
        create_task(title=f"Task {i}")

    response = client.get("/tasks", params={"limit": 2})

    body = response.json()
    assert len(body["items"]) == 2
    assert body["next_offset"] is not None


def test_list_tasks_rejects_large_limit(client):
    response = client.get("/tasks", params={"limit": 500})

    assert response.status_code == 422


def test_update_task(client, create_task):
    task = create_task()

    response = client.patch(f"/tasks/{task['id']}", json={"priority": "low"})

    assert response.status_code == 200
    assert response.json()["priority"] == "low"


def test_delete_task(client, create_task):
    task = create_task()

    response = client.delete(f"/tasks/{task['id']}")

    assert response.status_code == 204


def test_complete_task_sets_completed_at(client, create_task):
    task = create_task()

    response = client.post(f"/tasks/{task['id']}/complete")

    assert response.status_code == 200
    assert response.json()["status"] == "done"
    assert response.json()["completed_at"] is not None


def test_invalid_status_change_is_a_conflict(client, create_task):
    task = create_task()
    client.post(f"/tasks/{task['id']}/complete")

    response = client.patch(f"/tasks/{task['id']}", json={"status": "in_progress"})

    assert response.status_code == 409


def test_due_at_with_offset_is_rejected(client, team_id):
    response = client.post(
        "/tasks",
        json={
            "team_id": team_id,
            "title": "Ship it",
            "due_at": "2026-05-01T17:00:00+02:00",
        },
    )

    assert response.status_code == 422


@pytest.fixture
def member_id(client, team_id):
    body = {"team_id": team_id, "name": "Jo", "email": "jo@example.com"}
    return client.post("/members", json=body).json()["id"]


def test_unknown_assignee_is_rejected(client, team_id):
    body = {"team_id": team_id, "title": "Ship it", "assignee_id": 999}

    response = client.post("/tasks", json=body)

    assert response.status_code == 422


def test_assignee_from_another_team_is_rejected(client, member_id):
    other_id = client.post("/teams", json={"name": "Other"}).json()["id"]
    body = {"team_id": other_id, "title": "Ship it", "assignee_id": member_id}

    response = client.post("/tasks", json=body)

    assert response.status_code == 422


def test_reassigning_to_another_team_is_rejected(client, create_task):
    task = create_task()
    other_id = client.post("/teams", json={"name": "Other"}).json()["id"]
    outsider = client.post(
        "/members",
        json={"team_id": other_id, "name": "Sam", "email": "sam@example.com"},
    ).json()

    response = client.patch(
        f"/tasks/{task['id']}", json={"assignee_id": outsider["id"]}
    )

    assert response.status_code == 422


@pytest.mark.parametrize("field", ["title", "description", "priority", "status"])
def test_update_rejects_null_for_required_fields(client, create_task, field):
    task = create_task()

    response = client.patch(f"/tasks/{task['id']}", json={field: None})

    assert response.status_code == 422


def test_rejected_status_change_saves_nothing(client, create_task):
    task = create_task()
    client.post(f"/tasks/{task['id']}/complete")

    response = client.patch(
        f"/tasks/{task['id']}", json={"title": "Changed", "status": "in_progress"}
    )

    assert response.status_code == 409
    assert client.get(f"/tasks/{task['id']}").json()["title"] == "Write the docs"
