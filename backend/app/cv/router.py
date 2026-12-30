from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Form, HTTPException, UploadFile, status
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import select

from app.cv.extract import MAX_FILE_BYTES, CvFileError, clean_text, extract_text
from app.cv.models import Cv
from app.cv.redact import ContactKind, NameRequiredError, redact_contacts
from app.db import SessionDep

router = APIRouter(prefix="/cvs", tags=["cv"])

# Spellings of the owner's name. Used only to remove it from the text, never stored.
Name = Annotated[str, StringConstraints(max_length=100)]
Names = Annotated[list[Name], Field(min_length=1, max_length=5)]


class CvPreview(BaseModel):
    text: str
    removed: dict[ContactKind, int]


class CvCreate(BaseModel):
    text: str
    names: Names


class CvSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime


class CvDetails(CvSummary):
    redacted_text: str


@router.post("/preview")
def preview_cv(file: UploadFile, names: Annotated[Names, Form()]) -> CvPreview:
    """Read a CV file and remove contact data. Nothing is stored: the user reviews it first."""
    # Not async on purpose: parsing is slow, so FastAPI runs it in a worker thread
    try:
        text = extract_text(file.file.read(MAX_FILE_BYTES + 1))
        result = redact_contacts(text, names)
    except (CvFileError, NameRequiredError) as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    return CvPreview(text=result.text, removed=result.removed)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_cv(body: CvCreate, session: SessionDep) -> CvDetails:
    """Store the reviewed text. Contact data is removed again, in case an edit brought it back."""
    try:
        result = redact_contacts(clean_text(body.text), body.names)
    except (CvFileError, NameRequiredError) as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    cv = Cv(redacted_text=result.text)
    session.add(cv)
    await session.commit()
    return CvDetails.model_validate(cv)


@router.get("")
async def list_cvs(session: SessionDep) -> list[CvSummary]:
    cvs = await session.scalars(select(Cv).order_by(Cv.created_at.desc(), Cv.id))
    return [CvSummary.model_validate(cv) for cv in cvs]


@router.get("/{cv_id}")
async def get_cv(cv_id: UUID, session: SessionDep) -> CvDetails:
    return CvDetails.model_validate(await find_cv(cv_id, session))


@router.delete("/{cv_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_cv(cv_id: UUID, session: SessionDep) -> None:
    await session.delete(await find_cv(cv_id, session))
    await session.commit()


async def find_cv(cv_id: UUID, session: SessionDep) -> Cv:
    cv = await session.get(Cv, cv_id)
    if cv is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "CV not found.")
    return cv
