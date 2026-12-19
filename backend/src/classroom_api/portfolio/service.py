from datetime import UTC, datetime
from uuid import uuid4

from classroom_contracts.student_profile import (
    AbcRecord,
    AbcRecordInput,
    GrowthEntry,
    GrowthEntryInput,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from classroom_api.errors import BusinessError
from classroom_api.students.models import StudentRow

from .models import AbcRecordRow, GrowthEntryRow


def require_student_row(db: Session, id: str) -> StudentRow:
    row = db.get(StudentRow, id)
    if row is None:
        raise BusinessError(404, "NOT_FOUND", "学生档案不存在")
    return row

def to_abc(row: AbcRecordRow) -> AbcRecord:
    return AbcRecord.model_validate(
        {
            "id": row.id,
            "title": row.title,
            "observed_at": row.observed_at,
            "antecedent": row.antecedent,
            "behavior": row.behavior,
            "consequence": row.consequence,
            "note": row.note,
        }
    )

def to_growth(row: GrowthEntryRow) -> GrowthEntry:
    return GrowthEntry.model_validate(
        {
            "id": row.id,
            "kind": row.kind,
            "occurred_at": row.occurred_at,
            "title": row.title,
            "description": row.description,
            "asset_id": row.asset_id,
            "created_at": row.created_at,
        }
    )

def list_abc_records(db: Session, student_id: str) -> list[AbcRecord]:
    rows = db.scalars(
        select(AbcRecordRow)
        .where(AbcRecordRow.student_id == student_id)
        .order_by(AbcRecordRow.observed_at.desc(), AbcRecordRow.id)
    )
    return [to_abc(row) for row in rows]

def create_abc_record(db: Session, student_id: str, body: AbcRecordInput) -> AbcRecord:
    require_student_row(db, student_id)
    row = AbcRecordRow(
        id=str(uuid4()),
        student_id=student_id,
        title=body.title,
        observed_at=body.observed_at,
        antecedent=body.antecedent,
        behavior=body.behavior,
        consequence=body.consequence,
        note=body.note,
    )
    db.add(row)
    db.flush()
    return to_abc(row)

def update_abc_record(db: Session, student_id: str, record_id: str, body: AbcRecordInput) -> AbcRecord:
    row = db.scalar(select(AbcRecordRow).where(AbcRecordRow.id == record_id, AbcRecordRow.student_id == student_id))
    if row is None:
        raise BusinessError(404, "NOT_FOUND", "记录不存在")
    if "title" in body.model_fields_set:
        row.title = body.title
    row.observed_at = body.observed_at
    row.antecedent = body.antecedent
    row.behavior = body.behavior
    row.consequence = body.consequence
    row.note = body.note
    db.flush()
    return to_abc(row)


def delete_abc_record(db: Session, student_id: str, record_id: str) -> None:
    row = db.scalar(select(AbcRecordRow).where(AbcRecordRow.id == record_id, AbcRecordRow.student_id == student_id))
    if row is None:
        raise BusinessError(404, "NOT_FOUND", "记录不存在")
    db.delete(row)
    db.flush()


def list_growth_entries(db: Session, student_id: str) -> list[GrowthEntry]:
    rows = db.scalars(
        select(GrowthEntryRow)
        .where(GrowthEntryRow.student_id == student_id)
        .order_by(GrowthEntryRow.occurred_at.desc(), GrowthEntryRow.id)
    )
    return [to_growth(row) for row in rows]

def validate_growth_asset(db: Session, student_id: str, asset_id: str | None) -> None:
    student = require_student_row(db, student_id)
    if asset_id:
        from classroom_api.assets.service import get as get_asset

        asset = get_asset(db, asset_id, owner_id=student.owner_id)
        if asset.purpose != "portfolio":
            raise BusinessError(422, "INVALID_ARGUMENT", "成长记录附件必须是专用素材")


def create_growth_entry(db: Session, student_id: str, body: GrowthEntryInput) -> GrowthEntry:
    validate_growth_asset(db, student_id, body.asset_id)
    row = GrowthEntryRow(
        id=str(uuid4()),
        student_id=student_id,
        kind=body.kind,
        occurred_at=body.occurred_at,
        title=body.title,
        description=body.description,
        asset_id=body.asset_id,
        created_at=datetime.now(UTC),
    )
    db.add(row)
    db.flush()
    return to_growth(row)


def update_growth_entry(db: Session, student_id: str, entry_id: str, body: GrowthEntryInput) -> GrowthEntry:
    row = db.scalar(select(GrowthEntryRow).where(GrowthEntryRow.id == entry_id, GrowthEntryRow.student_id == student_id))
    if row is None:
        raise BusinessError(404, "NOT_FOUND", "记录不存在")
    validate_growth_asset(db, student_id, body.asset_id)
    row.kind = body.kind
    row.occurred_at = body.occurred_at
    row.title = body.title
    row.description = body.description
    row.asset_id = body.asset_id
    db.flush()
    return to_growth(row)


def delete_growth_entry(db: Session, student_id: str, entry_id: str) -> None:
    row = db.scalar(select(GrowthEntryRow).where(GrowthEntryRow.id == entry_id, GrowthEntryRow.student_id == student_id))
    if row is None:
        raise BusinessError(404, "NOT_FOUND", "记录不存在")
    db.delete(row)
    db.flush()
