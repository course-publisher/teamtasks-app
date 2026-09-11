"""Member endpoints."""

import sqlite3

from fastapi import APIRouter, HTTPException

from teamtasks.api.deps import DB
from teamtasks.models import Member, MemberCreate, MemberUpdate
from teamtasks.repository import members as members_repo
from teamtasks.repository import teams as teams_repo

router = APIRouter(prefix="/members", tags=["members"])


@router.post("", response_model=Member, status_code=201)
def create_member(data: MemberCreate, db: DB) -> Member:
    if teams_repo.fetchTeam(db, data.team_id) is None:
        raise HTTPException(status_code=404, detail="Team not found")
    try:
        return members_repo.create_member(db, data)
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409, detail="A member with that email already exists"
        ) from None


@router.get("", response_model=list[Member])
def list_members(db: DB, team_id: int | None = None) -> list[Member]:
    return members_repo.list_members(db, team_id=team_id)


@router.get("/{member_id}", response_model=Member)
def get_member(member_id: int, db: DB) -> Member:
    member = members_repo.get_member(db, member_id)
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found")
    return member


@router.patch("/{member_id}", response_model=Member)
def update_member(member_id: int, data: MemberUpdate, db: DB) -> Member:
    if members_repo.get_member(db, member_id) is None:
        raise HTTPException(status_code=404, detail="Member not found")
    try:
        return members_repo.update_member(
            db, member_id, data.model_dump(exclude_unset=True)
        )
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409, detail="A member with that email already exists"
        ) from None


@router.delete("/{member_id}", status_code=204)
def delete_member(member_id: int, db: DB) -> None:
    if not members_repo.delete_member(db, member_id):
        raise HTTPException(status_code=404, detail="Member not found")
