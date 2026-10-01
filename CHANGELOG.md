# Changelog

All notable changes to this project are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[semantic versioning](https://semver.org/).

## [0.2.0] - 2026-10-01

### Added

- Command-line tool with `list`, `add`, `done`, `seed` and `export` commands.
- Demo data seed and `scripts/reset_db.sh`.
- CSV export of tasks.
- Member timezones are now validated against the IANA timezone database.

### Changed

- Expanded the README with setup, API and CLI instructions.

## [0.1.0] - 2026-09-18

### Added

- REST API for teams, members, tasks and comments.
- Task list filters by status, assignee and tag, with pagination.
- Task status transitions and a `complete` endpoint.
- Overdue detection and a display status on every task.
