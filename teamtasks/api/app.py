"""FastAPI application factory."""

from fastapi import FastAPI

from teamtasks import __version__
from teamtasks.api.routes import comments, members, tasks, teams


def create_app() -> FastAPI:
    app = FastAPI(
        title="Team Tasks",
        version=__version__,
        description="A small task tracker for teams.",
    )
    app.include_router(teams.router)
    app.include_router(members.router)
    app.include_router(tasks.router)
    app.include_router(comments.router)

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
