# Team Tasks

A small task tracker for teams. Teams have members, members have tasks, and tasks have comments.
You can use it through a REST API or from the command line.

## What you need

- [git](https://git-scm.com/downloads)
- [uv](https://docs.astral.sh/uv/getting-started/installation/). uv installs Python 3.12 or later for you if you don't have it.

## Set up

```bash
git clone <this repository>
cd claude-course-exercises
uv sync
```

## Run the tests

```bash
uv run pytest
```

Lint with `uv run ruff check`.

## Demo data

```bash
uv run teamtasks seed
```

This creates `data/teamtasks.db` with three teams, their members and about sixty tasks. Set `TEAMTASKS_DB` to use a different file. To start again from scratch, run `scripts/reset_db.sh`.

## The API

```bash
uv run teamtasks serve
```

Then open <http://127.0.0.1:8000/docs> for the interactive docs.

The main resources are `/teams`, `/members`, `/tasks` and `/tasks/{task_id}/comments`.
Each team also has a digest at `/teams/{team_id}/digest`.

## The CLI

```bash
uv run teamtasks --help
```

## Project layout

| Path | What's there |
|---|---|
| `teamtasks/api/` | FastAPI app and routes |
| `teamtasks/models.py` | Pydantic models |
| `teamtasks/repository/` | SQL for each table |
| `teamtasks/services/` | Business rules (status changes, the digest) |
| `teamtasks/cli.py` | The command-line tool |
| `tests/` | The test suite |

## Licence

MIT. See [LICENSE](LICENSE).
