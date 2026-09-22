#!/usr/bin/env bash
# Delete the local database and fill it with fresh demo data.
set -euo pipefail

DB_PATH="${TEAMTASKS_DB:-data/teamtasks.db}"

rm -f "$DB_PATH"
echo "Deleted $DB_PATH"
uv run teamtasks seed
