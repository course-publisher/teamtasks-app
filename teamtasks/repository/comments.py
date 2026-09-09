"""Data access for task comments."""
import sqlite3

from teamtasks.db import utcnow
from teamtasks.models import Comment, CommentCreate


def _to_comment(row: sqlite3.Row) -> Comment:
    return Comment(id=row['id'], task_id=row['task_id'], author_id=row['author_id'], body=row['body'], created_at=row['created_at'])


def add_comment(conn: sqlite3.Connection, task_id: int, data: CommentCreate) -> Comment:
    cur = conn.execute(
        'INSERT INTO comments (task_id, author_id, body, created_at) VALUES (?, ?, ?, ?)',
        (task_id, data.author_id, data.body, utcnow().isoformat())
    )
    conn.commit()
    return get_comment(conn, cur.lastrowid)


def list_comments(conn: sqlite3.Connection, task_id: int) -> list[Comment]:
    rows = conn.execute('SELECT * FROM comments WHERE task_id = ? ORDER BY created_at, id', (task_id,)).fetchall()
    return [_to_comment(row) for row in rows]


def get_comment(conn: sqlite3.Connection, comment_id: int) -> Comment | None:
    row = conn.execute('SELECT * FROM comments WHERE id = ?', (comment_id,)).fetchone()
    return _to_comment(row) if row else None


def update_comment(conn: sqlite3.Connection, comment_id: int, body: str) -> Comment | None:
    conn.execute('UPDATE comments SET body = ? WHERE id = ?', (body, comment_id))
    conn.commit()
    return get_comment(conn, comment_id)


def delete_comment(conn: sqlite3.Connection, comment_id: int) -> bool:
    cur = conn.execute('DELETE FROM comments WHERE id = ?', (comment_id,))
    conn.commit()
    return cur.rowcount > 0
