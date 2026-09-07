"""Runtime configuration."""

import os
from pathlib import Path

DEFAULT_DB_PATH = Path("data") / "teamtasks.db"


def database_path() -> Path:
    """Return the SQLite database path, honouring the TEAMTASKS_DB variable."""
    return Path(os.environ.get("TEAMTASKS_DB", DEFAULT_DB_PATH))
