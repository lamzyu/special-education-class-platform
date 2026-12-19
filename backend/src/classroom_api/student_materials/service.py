from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from classroom_api.errors import BusinessError
from classroom_api.lessons.models import LessonRow

from .models import StudentMaterialsRow


def validate_assets(db: Session, materials: list, owner_id: str):
    from classroom_api.assets.service import get as get_asset

    for material in materials:
        for block in material.blocks:
            if block.type == "image":
                try:
                    asset = get_asset(db, block.asset_id, owner_id=owner_id)
                except BusinessError as exc:
                    raise BusinessError(422, "INVALID_ARGUMENT", "学生材料图片不存在") from exc
                if asset.purpose != "teaching":
                    raise BusinessError(422, "INVALID_ARGUMENT", "成长袋附件不能用于学生材料")


def find_by_lesson(db: Session, lesson_id: str, *, lock: bool = False):
    query = select(StudentMaterialsRow).where(StudentMaterialsRow.lesson_id == lesson_id)
    return db.scalar(query.with_for_update() if lock else query)


def replace(db: Session, lesson: LessonRow, materials: list, source_plan_version: int):
    row = find_by_lesson(db, lesson.id, lock=True) if lesson.plan else None
    value = [item.model_dump(mode="json", exclude={"task_ids"}) for item in materials]
    if row is None:
        row = StudentMaterialsRow(
            id=str(uuid4()), owner_id=lesson.owner_id, lesson_id=lesson.id if lesson.plan else None,
            lesson_title=lesson.title, source_plan_version=source_plan_version,
            revision=1, materials=value, updated_at=datetime.now(UTC),
        )
        db.add(row)
    else:
        row.lesson_title = lesson.title
        row.source_plan_version = source_plan_version
        row.materials = value
        row.revision += 1
        row.updated_at = datetime.now(UTC)
    db.flush()
    return row


def get_owned(db: Session, material_id: str, owner_id: str, *, lock: bool = False):
    query = select(StudentMaterialsRow).where(
        StudentMaterialsRow.id == material_id, StudentMaterialsRow.owner_id == owner_id
    )
    row = db.scalar(query.with_for_update() if lock else query)
    if row is None:
        raise BusinessError(404, "NOT_FOUND", "学生材料不存在")
    return row
