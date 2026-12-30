import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import LlmMode, Settings
from app.cv.router import router as cv_router
from app.db import create_engine
from app.health import router as health_router
from app.jobs.router import router as jobs_router

# uvicorn configures this logger, so messages show up without extra logging setup
logger = logging.getLogger("uvicorn.error")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    log_llm_mode(settings)

    engine = create_engine(settings)  # connects on first use, not here

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await engine.dispose()

    app = FastAPI(
        lifespan=lifespan,
        title="Job Fit Debate API",
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.state.settings = settings
    app.state.engine = engine
    app.include_router(health_router, prefix="/api")
    app.include_router(cv_router, prefix="/api")
    app.include_router(jobs_router, prefix="/api")
    return app


def log_llm_mode(settings: Settings) -> None:
    logger.info("LLM calls: %s", "real" if settings.use_real_llms else "mock")
    missing = settings.missing_api_keys
    if settings.llm_mode is LlmMode.AUTO and 0 < len(missing) < 3:
        logger.warning("Some API keys are set, but all LLMs are mocked. Missing: %s", missing)
