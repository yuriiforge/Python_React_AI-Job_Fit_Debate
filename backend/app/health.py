import asyncio
import logging
from typing import Literal

from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel

from app import db

READY_TIMEOUT_SECONDS = 5

logger = logging.getLogger("uvicorn.error")
router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


class ReadyResponse(BaseModel):
    status: Literal["ok", "unavailable"]
    database: Literal["ok", "unavailable"]


@router.get("/health")
async def health() -> HealthResponse:
    """Liveness only: says the process is up, without touching any dependency."""
    return HealthResponse()


@router.get("/health/ready", responses={503: {"model": ReadyResponse}})
async def ready(request: Request, response: Response) -> ReadyResponse:
    """Readiness: checks the database too. Not for frequent polling, it wakes a sleeping one."""
    try:
        async with asyncio.timeout(READY_TIMEOUT_SECONDS):
            await db.ping(request.app.state.engine)
    except Exception as error:  # whatever went wrong, the app is not ready
        # Only the type: driver messages can contain connection details
        logger.warning("Database is unavailable: %s", type(error).__name__)
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ReadyResponse(status="unavailable", database="unavailable")
    return ReadyResponse(status="ok", database="ok")
