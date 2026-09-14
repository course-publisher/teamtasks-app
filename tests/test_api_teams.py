def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_and_get_team(client):
    created = client.post("/teams", json={"name": "Platform"})

    assert created.status_code == 201
    team_id = created.json()["id"]
    response = client.get(f"/teams/{team_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "Platform"


def test_duplicate_team_name_is_a_conflict(client):
    client.post("/teams", json={"name": "Platform"})

    response = client.post("/teams", json={"name": "Platform"})

    assert response.status_code == 409


def test_team_name_is_required(client):
    response = client.post("/teams", json={"name": ""})

    assert response.status_code == 422


def test_missing_team_is_404(client):
    response = client.get("/teams/999")

    assert response.status_code == 404


def test_list_teams(client):
    for name in ["Mobile", "Data"]:
        client.post("/teams", json={"name": name})

    response = client.get("/teams")

    assert [team["name"] for team in response.json()] == ["Data", "Mobile"]


def test_delete_team(client):
    team_id = client.post("/teams", json={"name": "Platform"}).json()["id"]

    response = client.delete(f"/teams/{team_id}")

    assert response.status_code == 204
    assert client.get(f"/teams/{team_id}").status_code == 404


def test_rename_team(client):
    team_id = client.post("/teams", json={"name": "Platform"}).json()["id"]

    response = client.patch(f"/teams/{team_id}", json={"name": "Infrastructure"})

    assert response.status_code == 200
    assert response.json()["name"] == "Infrastructure"


def test_rename_to_existing_name_is_a_conflict(client):
    client.post("/teams", json={"name": "Mobile"})
    team_id = client.post("/teams", json={"name": "Platform"}).json()["id"]

    response = client.patch(f"/teams/{team_id}", json={"name": "Mobile"})

    assert response.status_code == 409
