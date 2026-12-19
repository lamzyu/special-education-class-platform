from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from classroom_api.db import Base


class AbcRecordRow(Base):
    __tablename__ = "abc_records"
    title: Mapped[str] = mapped_column(Text, default="", server_default="")
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    student_id: Mapped[str] = mapped_column(ForeignKey("students.id"), index=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    antecedent: Mapped[str] = mapped_column(String(2000))
    behavior: Mapped[str] = mapped_column(String(2000))
    consequence: Mapped[str] = mapped_column(String(2000))
    note: Mapped[str] = mapped_column(String(1000))

class GrowthEntryRow(Base):
    __tablename__ = "growth_entries"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    student_id: Mapped[str] = mapped_column(ForeignKey("students.id"), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    occurred_at: Mapped[date] = mapped_column(Date)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(String(2000))
    asset_id: Mapped[str | None] = mapped_column(ForeignKey("assets.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

class CheckinDayRow(Base):
    __tablename__ = "checkin_days"
    __table_args__ = (UniqueConstraint("student_id", "day", name="uq_checkin_day_student"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    student_id: Mapped[str] = mapped_column(ForeignKey("students.id"), index=True)
    day: Mapped[date] = mapped_column(Date)
    skipped: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

class CheckinEntryRow(Base):
    __tablename__ = "checkin_entries"
    __table_args__ = (Index("ix_checkin_entries_student_day", "student_id", "day"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    student_id: Mapped[str] = mapped_column(ForeignKey("students.id"))
    day: Mapped[date] = mapped_column(Date)
    category: Mapped[str] = mapped_column(String(20))
    item: Mapped[str] = mapped_column(String(50))
    note: Mapped[str] = mapped_column(String(500))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
