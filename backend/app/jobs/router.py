from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict, StringConstraints
from sqlalchemy import select

from app.db import SessionDep
from app.jobs.models import Job
from app.jobs.sections import JobSection, split_sections
from app.text import normalize_text

MIN_JOB_CHARS = 100
MAX_JOB_CHARS = 30_000
MAX_TITLE_CHARS = 200

router = APIRouter(prefix="/jobs", tags=["jobs"])


class JobCreate(BaseModel):
    text: str
    # Taken from the first line of the text when empty
    title: Annotated[str, StringConstraints(max_length=MAX_TITLE_CHARS)] = ""


class JobSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    created_at: datetime


class JobDetails(JobSummary):
    text: str
    sections: list[JobSection]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_job(body: JobCreate, session: SessionDep) -> JobDetails:
    text = normalize_text(body.text)
    if len(text) < MIN_JOB_CHARS:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "The job description is too short. Paste the full text."
        )
    if len(text) > MAX_JOB_CHARS:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"The job description is longer than {MAX_JOB_CHARS:,} characters.",
        )
    job = Job(
        title=(" ".join(normalize_text(body.title).split()) or text.splitlines()[0])[
            :MAX_TITLE_CHARS
        ],
        text=text,
        sections=[section.model_dump(mode="json") for section in split_sections(text)],
    )
    session.add(job)
    await session.commit()
    return JobDetails.model_validate(job)


@router.get("")
async def list_jobs(session: SessionDep) -> list[JobSummary]:
    jobs = await session.scalars(select(Job).order_by(Job.created_at.desc(), Job.id))
    return [JobSummary.model_validate(job) for job in jobs]


@router.get("/{job_id}")
async def get_job(job_id: UUID, session: SessionDep) -> JobDetails:
    return JobDetails.model_validate(await find_job(job_id, session))


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_job(job_id: UUID, session: SessionDep) -> None:
    await session.delete(await find_job(job_id, session))
    await session.commit()


async def find_job(job_id: UUID, session: SessionDep) -> Job:
    job = await session.get(Job, job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found.")
    return job
