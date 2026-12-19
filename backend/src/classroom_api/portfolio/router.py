from classroom_contracts.http import Envelope, Items
from classroom_contracts.student_profile import (
    AbcRecord,
    AbcRecordInput,
    GrowthEntry,
    GrowthEntryInput,
)
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from classroom_api.auth.access import require_student
from classroom_api.auth.service import require_user
from classroom_api.db import get_db

from . import service

router = APIRouter(tags=["portfolio"], dependencies=[Depends(require_user)])


@router.get(
    "/students/{id}/abc-records",
    response_model=Envelope[Items[AbcRecord]],
    dependencies=[Depends(require_student)],
)
def abc_records(id: str, db: Session = Depends(get_db)):
    return Envelope(data=Items(items=service.list_abc_records(db, id)))


@router.post(
    "/students/{id}/abc-records",
    status_code=201,
    response_model=Envelope[AbcRecord],
    dependencies=[Depends(require_student)],
)
def create_abc_record(id: str, body: AbcRecordInput, db: Session = Depends(get_db)):
    return Envelope(data=service.create_abc_record(db, id, body))


@router.put(
    "/students/{id}/abc-records/{record_id}",
    response_model=Envelope[AbcRecord],
    dependencies=[Depends(require_student)],
)
def update_abc_record(id: str, record_id: str, body: AbcRecordInput, db: Session = Depends(get_db)):
    return Envelope(data=service.update_abc_record(db, id, record_id, body))


@router.get(
    "/students/{id}/growth-entries",
    response_model=Envelope[Items[GrowthEntry]],
    dependencies=[Depends(require_student)],
)
def growth_entries(id: str, db: Session = Depends(get_db)):
    return Envelope(data=Items(items=service.list_growth_entries(db, id)))


@router.post(
    "/students/{id}/growth-entries",
    status_code=201,
    response_model=Envelope[GrowthEntry],
    dependencies=[Depends(require_student)],
)
def create_growth_entry(id: str, body: GrowthEntryInput, db: Session = Depends(get_db)):
    return Envelope(data=service.create_growth_entry(db, id, body))


@router.delete(
    "/students/{id}/abc-records/{record_id}",
    response_model=Envelope[bool],
    dependencies=[Depends(require_student)],
)
def delete_abc_record(id: str, record_id: str, db: Session = Depends(get_db)):
    service.delete_abc_record(db, id, record_id)
    return Envelope(data=True)


@router.put(
    "/students/{id}/growth-entries/{entry_id}",
    response_model=Envelope[GrowthEntry],
    dependencies=[Depends(require_student)],
)
def update_growth_entry(id: str, entry_id: str, body: GrowthEntryInput, db: Session = Depends(get_db)):
    return Envelope(data=service.update_growth_entry(db, id, entry_id, body))


@router.delete(
    "/students/{id}/growth-entries/{entry_id}",
    response_model=Envelope[bool],
    dependencies=[Depends(require_student)],
)
def delete_growth_entry(id: str, entry_id: str, db: Session = Depends(get_db)):
    service.delete_growth_entry(db, id, entry_id)
    return Envelope(data=True)
