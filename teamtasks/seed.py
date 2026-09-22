"""Demo data for local development.

The data is generated from a fixed random seed, so every run produces the same
teams, members and tasks. Due dates are relative to today, so there is always
something overdue, due today and due tomorrow.
"""

import random
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from teamtasks.models import CommentCreate, MemberCreate, TaskCreate, TeamCreate
from teamtasks.repository import comments as comments_repo
from teamtasks.repository import members as members_repo
from teamtasks.repository import tasks as tasks_repo
from teamtasks.repository import teams as teams_repo
from teamtasks.services.transitions import apply_status

TEAMS: dict[str, list[tuple[str, str]]] = {
    "Platform": [
        ("Amara Osei", "Europe/London"),
        ("Kenji Watanabe", "Asia/Tokyo"),
        ("Dana Whitfield", "America/New_York"),
        ("Ravi Menon", "Asia/Kolkata"),
    ],
    "Mobile": [
        ("Sofia Lindqvist", "Europe/Stockholm"),
        ("Marcus Hale", "America/Los_Angeles"),
        ("Mei Chen", "Australia/Sydney"),
    ],
    "Data": [
        ("Tomasz Nowak", "Europe/Warsaw"),
        ("Grace Adeyemi", "Africa/Lagos"),
        ("Liam Byrne", "UTC"),
    ],
}

TITLES = [
    "Rotate staging database credentials",
    "Fix flaky login test",
    "Add rate limiting to the public API",
    "Write runbook for on-call handover",
    "Upgrade Python base image",
    "Investigate slow task search",
    "Design empty state for the task list",
    "Add dark mode to settings screen",
    "Crash when opening a task with no comments",
    "Review push notification copy",
    "Prepare release notes for the next version",
    "Migrate nightly report to the new scheduler",
    "Clean up unused feature flags",
    "Add retry to the CSV import job",
    "Document the backup and restore process",
    "Archive projects older than two years",
    "Check accessibility of the date picker",
    "Reduce app start-up time",
    "Set up alerts for failed deployments",
    "Tidy up the onboarding checklist",
    "Benchmark the new search index",
    "Replace deprecated chart library",
    "Agree naming for the analytics events",
    "Load test the comments endpoint",
    "Remove old API version from the docs",
]

TAGS = ["backend", "frontend", "mobile", "ops", "docs", "security", "ux", "data"]

COMMENTS = [
    "I've started on this, should have a draft by tomorrow.",
    "Blocked until the staging environment is back.",
    "Can someone pair with me on this?",
    "Moved the due date, see the planning notes.",
    "Done locally, waiting for review.",
    "This turned out to be bigger than expected.",
    "Customer support asked about this again today.",
    "Let's discuss at stand-up.",
]

DUE_HOURS = [0, 9, 9, 12, 15, 17, 17, 18]


@dataclass
class SeedSummary:
    teams: int = 0
    members: int = 0
    tasks: int = 0
    comments: int = 0


def _email(name: str) -> str:
    return name.lower().replace(" ", ".") + "@example.com"


def seed_database(
    conn: sqlite3.Connection,
    today: date | None = None,
    task_count: int = 60,
    seed: int = 42,
) -> SeedSummary:
    """Fill an empty database with demo teams, members, tasks and comments."""
    rng = random.Random(seed)
    today = today or date.today()
    summary = SeedSummary()
    members_by_team: dict[int, list[int]] = {}

    for team_name, people in TEAMS.items():
        team = teams_repo.create_team(conn, TeamCreate(name=team_name))
        summary.teams += 1
        members_by_team[team.id] = []
        for name, timezone in people:
            member = members_repo.create_member(
                conn,
                MemberCreate(
                    team_id=team.id, name=name, email=_email(name), timezone=timezone
                ),
            )
            members_by_team[team.id].append(member.id)
            summary.members += 1

    team_ids = list(members_by_team)
    task_ids: list[int] = []
    for _ in range(task_count):
        team_id = rng.choice(team_ids)
        assignee_id = (
            rng.choice(members_by_team[team_id]) if rng.random() > 0.1 else None
        )
        due_day = today + timedelta(days=rng.randint(-10, 14))
        due_at = datetime.combine(due_day, time(hour=rng.choice(DUE_HOURS)))
        tags = rng.sample(TAGS, k=rng.randint(1, 2)) if rng.random() > 0.3 else None
        task = tasks_repo.create_task(
            conn,
            TaskCreate(
                team_id=team_id,
                title=rng.choice(TITLES),
                assignee_id=assignee_id,
                priority=rng.choice(["low", "medium", "medium", "high"]),
                due_at=due_at if rng.random() > 0.1 else None,
                tags=tags,
            ),
        )
        roll = rng.random()
        if roll < 0.25:
            apply_status(conn, task, "done")
        elif roll < 0.5:
            apply_status(conn, task, "in_progress")
        task_ids.append(task.id)
        summary.tasks += 1

    # Always include one urgent ops task, so demos have something to talk about.
    platform_id = team_ids[0]
    renewal = tasks_repo.create_task(
        conn,
        TaskCreate(
            team_id=platform_id,
            title="Renew TLS certificate for the status page",
            assignee_id=members_by_team[platform_id][0],
            priority="high",
            due_at=datetime.combine(today + timedelta(days=1), time.min),
            tags=["ops", "security"],
        ),
    )
    task_ids.append(renewal.id)
    summary.tasks += 1

    all_members = [m for ids in members_by_team.values() for m in ids]
    for _ in range(task_count * 2 // 3):
        comments_repo.add_comment(
            conn,
            rng.choice(task_ids),
            CommentCreate(author_id=rng.choice(all_members), body=rng.choice(COMMENTS)),
        )
        summary.comments += 1

    return summary
