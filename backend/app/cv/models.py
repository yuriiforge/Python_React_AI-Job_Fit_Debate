from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Cv(Base):
    """A CV without contact data. The original file and the owner's name are never stored."""

    __tablename__ = "cvs"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    redacted_text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
