from fastapi import FastAPI

from app.health import router as health_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="Job Fit Debate API",
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.include_router(health_router, prefix="/api")
    return app
