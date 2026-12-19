from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from classroom_api.db import Base


class PreparationSessionRow(Base):
    __tablename__ = "preparation_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.id"), index=True)
    domain: Mapped[str] = mapped_column(String(32))
    revision: Mapped[int] = mapped_column(Integer, default=1)
    inputs: Mapped[dict] = mapped_column(JSONB)
    draft: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    brief: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    brief_revision: Mapped[int] = mapped_column(Integer, default=0)
    confirmed_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    context_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    active_interaction_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PreparationInteractionRow(Base):
    __tablename__ = "preparation_interactions"
    __table_args__ = (UniqueConstraint("session_id", "request_id", name="uq_preparation_request"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("preparation_sessions.id"), index=True)
    request_id: Mapped[str] = mapped_column(String(36))
    stage: Mapped[str] = mapped_column(String(16))
    message: Mapped[str] = mapped_column(String(6000))
    fingerprint: Mapped[str] = mapped_column(String(64))
    context_hash: Mapped[str] = mapped_column(String(64))
    request_snapshot: Mapped[dict] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(16))
    attempt_id: Mapped[str] = mapped_column(String(36))
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    response: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
