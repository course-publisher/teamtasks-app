"""Shared FastAPI dependencies."""

import sqlite3
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends

from teamtasks.db import connect, init_db


def get_db() -> Iterator[sqlite3.Connection]:
    """Open a database connection for the length of one request."""
    conn = connect()
    init_db(conn)
    try:
        yield conn
    finally:
        conn.close()


DB = Annotated[sqlite3.Connection, Depends(get_db)]
