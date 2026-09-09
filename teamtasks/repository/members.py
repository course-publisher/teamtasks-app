"""Data access for team members."""

import sqlite3
from typing import Any

from teamtasks.db import utcnow
from teamtasks.models import Member, MemberCreate


def _to_member(row: sqlite3.Row) -> Member:
    return Member(
        id=row["id"],
        team_id=row["team_id"],
        name=row["name"],
        email=row["email"],
        timezone=row["timezone"],
        created_at=row["created_at"],
    )


def create_member(conn: sqlite3.Connection, data: MemberCreate) -> Member:
    cur = conn.execute(
        "INSERT INTO members (team_id, name, email, timezone, created_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (data.team_id, data.name, data.email, data.timezone, utcnow().isoformat()),
    )
    conn.commit()
    return get_member(conn, cur.lastrowid)


def get_member(conn: sqlite3.Connection, member_id: int) -> Member | None:
    row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
    return _to_member(row) if row else None


def list_members(conn: sqlite3.Connection, team_id: int | None = None) -> list[Member]:
    if team_id is None:
        rows = conn.execute("SELECT * FROM members ORDER BY name").fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM members WHERE team_id = ? ORDER BY name", (team_id,)
        ).fetchall()
    return [_to_member(row) for row in rows]


def update_member(
    conn: sqlite3.Connection, member_id: int, fields: dict[str, Any]
) -> Member | None:
    allowed = {"name", "email", "timezone"}
    unknown = set(fields) - allowed
    if unknown:
        raise ValueError(f"cannot update fields: {sorted(unknown)}")
    if fields:
        assignments = ", ".join(f"{key} = ?" for key in fields)
        conn.execute(
            f"UPDATE members SET {assignments} WHERE id = ?",
            (*fields.values(), member_id),
        )
        conn.commit()
    return get_member(conn, member_id)


def delete_member(conn: sqlite3.Connection, member_id: int) -> bool:
    cur = conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
    conn.commit()
    return cur.rowcount > 0
