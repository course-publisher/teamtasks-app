"""Team endpoints."""

import sqlite3
from datetime import date

from fastapi import APIRouter, HTTPException

from teamtasks.api.deps import DB
from teamtasks.models import Team, TeamCreate, TeamUpdate
from teamtasks.repository import teams as teams_repo
from teamtasks.services.digest import Digest, build_digest

router = APIRouter(prefix="/teams", tags=["teams"])


@router.post("", response_model=Team, status_code=201)
def create_team(data: TeamCreate, db: DB) -> Team:
    try:
        return teams_repo.create_team(db, data)
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409, detail="A team with that name already exists"
        ) from None


@router.get("", response_model=list[Team])
def list_teams(db: DB) -> list[Team]:
    return teams_repo.list_teams(db)


@router.get("/{team_id}", response_model=Team)
def get_team(team_id: int, db: DB) -> Team:
    team = teams_repo.fetchTeam(db, team_id)
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found")
    return team


@router.patch("/{team_id}", response_model=Team)
def rename_team(team_id: int, data: TeamUpdate, db: DB) -> Team:
    if teams_repo.fetchTeam(db, team_id) is None:
        raise HTTPException(status_code=404, detail="Team not found")
    try:
        return teams_repo.rename_team(db, team_id, data.name)
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409, detail="A team with that name already exists"
        ) from None


@router.delete("/{team_id}", status_code=204)
def delete_team(team_id: int, db: DB) -> None:
    if not teams_repo.delete_team(db, team_id):
        raise HTTPException(status_code=404, detail="Team not found")


@router.get("/{team_id}/digest", response_model=Digest)
def team_digest(team_id: int, db: DB, day: date | None = None) -> Digest:
    digest = build_digest(db, team_id, today=day)
    if digest is None:
        raise HTTPException(status_code=404, detail="Team not found")
    return digest
