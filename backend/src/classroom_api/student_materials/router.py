from datetime import UTC, datetime

from classroom_contracts.http import Envelope, Items
from classroom_contracts.student_materials import MaterialSet, MaterialUpdate
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from classroom_api.auth.access import require_lesson
from classroom_api.auth.service import require_user
from classroom_api.db import get_db
from classroom_api.errors import BusinessError

from . import service
from .models import StudentMaterialsRow

router = APIRouter(tags=["student-materials"], dependencies=[Depends(require_user)])


def dto(row: StudentMaterialsRow) -> MaterialSet:
    return MaterialSet.model_validate(row, from_attributes=True)


@router.get("/student-materials", response_model=Envelope[Items[MaterialSet]])
def listing(db: Session = Depends(get_db), user=Depends(require_user)):
    rows = db.scalars(select(StudentMaterialsRow).where(
        StudentMaterialsRow.owner_id == user.id
    ).order_by(StudentMaterialsRow.updated_at.desc()))
    return Envelope(data=Items(items=[dto(row) for row in rows]))


@router.get("/lessons/{id}/student-materials", response_model=Envelope[Items[MaterialSet]],
            dependencies=[Depends(require_lesson)])
def by_lesson(id: str, db: Session = Depends(get_db)):
    row = service.find_by_lesson(db, id)
    return Envelope(data=Items(items=[dto(row)] if row else []))


@router.get("/student-materials/{material_id}", response_model=Envelope[MaterialSet])
def read(material_id: str, db: Session = Depends(get_db), user=Depends(require_user)):
    return Envelope(data=dto(service.get_owned(db, material_id, user.id)))


@router.put("/student-materials/{material_id}", response_model=Envelope[MaterialSet])
def update(material_id: str, body: MaterialUpdate, db: Session = Depends(get_db), user=Depends(require_user)):
    row = service.get_owned(db, material_id, user.id, lock=True)
    if row.revision != body.expected_revision:
        raise BusinessError(409, "VERSION_CONFLICT", "学生材料已更新，请重新读取")
    if any(block.type == "image" for item in body.materials if item.section == "visual_schedule" for block in item.blocks):
        raise BusinessError(422, "INVALID_ARGUMENT", "视觉日程暂不支持图片")
    service.validate_assets(db, body.materials, user.id)
    row.materials = [item.model_dump(mode="json") for item in body.materials]
    row.revision += 1
    row.updated_at = datetime.now(UTC)
    db.flush()
    return Envelope(data=dto(row))


@router.delete("/student-materials/{material_id}", response_model=Envelope[bool])
def delete(material_id: str, db: Session = Depends(get_db), user=Depends(require_user)):
    row = service.get_owned(db, material_id, user.id, lock=True)
    db.delete(row)
    db.flush()
    return Envelope(data=True)
