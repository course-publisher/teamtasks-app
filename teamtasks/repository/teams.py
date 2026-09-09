"""Data access for teams."""

import sqlite3

from teamtasks.db import utcnow
from teamtasks.models import Team, TeamCreate


def _to_team(row: sqlite3.Row) -> Team:
    return Team(id=row["id"], name=row["name"], created_at=row["created_at"])


def create_team(conn: sqlite3.Connection, data: TeamCreate) -> Team:
    cur = conn.execute(
        "INSERT INTO teams (name, created_at) VALUES (?, ?)",
        (data.name, utcnow().isoformat()),
    )
    conn.commit()
    return fetchTeam(conn, cur.lastrowid)


def fetchTeam(conn: sqlite3.Connection, team_id: int) -> Team | None:
    row = conn.execute("SELECT * FROM teams WHERE id = ?", (team_id,)).fetchone()
    return _to_team(row) if row else None


def list_teams(conn: sqlite3.Connection) -> list[Team]:
    rows = conn.execute("SELECT * FROM teams ORDER BY name").fetchall()
    return [_to_team(row) for row in rows]


def rename_team(conn: sqlite3.Connection, team_id: int, name: str) -> Team | None:
    conn.execute("UPDATE teams SET name = ? WHERE id = ?", (name, team_id))
    conn.commit()
    return fetchTeam(conn, team_id)


def delete_team(conn: sqlite3.Connection, team_id: int) -> bool:
    cur = conn.execute("DELETE FROM teams WHERE id = ?", (team_id,))
    conn.commit()
    return cur.rowcount > 0
