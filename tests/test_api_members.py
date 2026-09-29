import pytest


@pytest.fixture
def team_id(client):
    return client.post("/teams", json={"name": "Platform"}).json()["id"]


def test_create_member(client, team_id):
    response = client.post(
        "/members",
        json={
            "team_id": team_id,
            "name": "Alex Example",
            "email": "alex@example.com",
            "timezone": "Europe/London",
        },
    )

    assert response.status_code == 201
    assert response.json()["timezone"] == "Europe/London"


def test_create_member_for_missing_team_is_404(client):
    response = client.post(
        "/members", json={"team_id": 999, "name": "Jo", "email": "jo@example.com"}
    )

    assert response.status_code == 404


def test_duplicate_email_is_a_conflict(client, team_id):
    body = {"team_id": team_id, "name": "Jo", "email": "jo@example.com"}
    client.post("/members", json=body)

    response = client.post("/members", json=body)

    assert response.status_code == 409


def test_list_members_by_team(client, team_id):
    other_id = client.post("/teams", json={"name": "Other"}).json()["id"]
    client.post(
        "/members", json={"team_id": team_id, "name": "Jo", "email": "jo@example.com"}
    )
    client.post(
        "/members",
        json={"team_id": other_id, "name": "Sam", "email": "sam@example.com"},
    )

    response = client.get("/members", params={"team_id": team_id})

    assert [m["name"] for m in response.json()] == ["Jo"]


def test_delete_member(client, team_id):
    member_id = client.post(
        "/members", json={"team_id": team_id, "name": "Jo", "email": "jo@example.com"}
    ).json()["id"]

    response = client.delete(f"/members/{member_id}")

    assert response.status_code == 204
    assert client.get(f"/members/{member_id}").status_code == 404


@pytest.fixture
def member_id(client, team_id):
    body = {"team_id": team_id, "name": "Jo", "email": "jo@example.com"}
    return client.post("/members", json=body).json()["id"]


def test_update_member(client, member_id):
    response = client.patch(f"/members/{member_id}", json={"name": "Jo Smith"})

    assert response.status_code == 200
    assert response.json()["name"] == "Jo Smith"


def test_update_member_rejects_null_name(client, member_id):
    response = client.patch(f"/members/{member_id}", json={"name": None})

    assert response.status_code == 422


def test_update_member_to_existing_email_is_a_conflict(client, team_id, member_id):
    client.post(
        "/members",
        json={"team_id": team_id, "name": "Sam", "email": "sam@example.com"},
    )

    response = client.patch(f"/members/{member_id}", json={"email": "sam@example.com"})

    assert response.status_code == 409


def test_update_member_rejects_unknown_timezone(client, member_id):
    response = client.patch(f"/members/{member_id}", json={"timezone": "Mars/Base"})

    assert response.status_code == 422
