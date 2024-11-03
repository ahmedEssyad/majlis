from fastapi import FastAPI

from majlis.db import init_db
from majlis.jobs import router as jobs_router
from majlis.logging import configure_logging
from majlis.ui import router as ui_router
from majlis.ws import router as ws_router


def create_app() -> FastAPI:
    configure_logging()
    init_db()
    app = FastAPI(title="majlis", version="0.1.0")
    app.include_router(jobs_router)
    app.include_router(ws_router)
    app.include_router(ui_router)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
