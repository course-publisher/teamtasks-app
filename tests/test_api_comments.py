import pytest


@pytest.fixture
def task_id(client):
    team_id = client.post("/teams", json={"name": "Platform"}).json()["id"]
    body = {"team_id": team_id, "title": "Write the docs"}
    return client.post("/tasks", json=body).json()["id"]


def test_add_comment(client, task_id):
    response = client.post(f"/tasks/{task_id}/comments", json={"body": "On it."})

    assert response.status_code == 201
    assert response.json()["body"] == "On it."


def test_list_comments(client, task_id):
    for body in ["First", "Second"]:
        client.post(f"/tasks/{task_id}/comments", json={"body": body})

    response = client.get(f"/tasks/{task_id}/comments")

    assert [c["body"] for c in response.json()] == ["First", "Second"]


def test_empty_comment_is_rejected(client, task_id):
    response = client.post(f"/tasks/{task_id}/comments", json={"body": ""})

    assert response.status_code == 422


def test_update_comment(client, task_id):
    comment = client.post(f"/tasks/{task_id}/comments", json={"body": "Draft"}).json()

    response = client.patch(
        f"/tasks/{task_id}/comments/{comment['id']}", json={"body": "Final"}
    )

    assert response.status_code == 200
    assert response.json()["body"] == "Final"


def test_delete_comment(client, task_id):
    comment = client.post(f"/tasks/{task_id}/comments", json={"body": "Oops"}).json()

    response = client.delete(f"/tasks/{task_id}/comments/{comment['id']}")

    assert response.status_code == 204
    assert client.get(f"/tasks/{task_id}/comments").json() == []


def test_comment_with_unknown_author_is_rejected(client, task_id):
    response = client.post(
        f"/tasks/{task_id}/comments", json={"body": "Hello", "author_id": 999}
    )

    assert response.status_code == 422
