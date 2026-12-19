from datetime import UTC, datetime
from uuid import uuid4

from classroom_contracts.models import Report, ReportDraft
from classroom_contracts.planned import ReportAction, ReportPatch, ReportSummary, TeacherReportCreate
from sqlalchemy import select
from sqlalchemy.orm import Session

from classroom_api.errors import BusinessError
from classroom_api.lessons import service as lessons

from .models import ReportRow


def get(db: Session, report_id: str) -> ReportRow:
    row = db.get(ReportRow, report_id)
    if row is None:
        raise BusinessError(404, "NOT_FOUND", "报告不存在")
    return row


def to_dto(db: Session, row: ReportRow) -> Report:
    lesson = lessons.get(db, row.lesson_id)
    values = {name: getattr(row, name) for name in Report.model_fields if name != "is_stale"}
    return Report(
        **values,
        is_stale=(
            row.source_plan_version != lesson.plan_version
            or row.source_record_version != lesson.record_version
        ),
    )


def listing(db: Session, lesson_id: str):
    lessons.get(db, lesson_id)
    rows = db.scalars(
        select(ReportRow)
        .where(ReportRow.lesson_id == lesson_id)
        .order_by(ReportRow.generated_at.desc(), ReportRow.id.desc())
        .limit(1)
    )
    return [ReportSummary.model_validate(to_dto(db, row).model_dump()) for row in rows]


def save_agent_draft(db: Session, lesson, job_id: str, draft: ReportDraft) -> Report:
    if lesson.status != "completed":
        raise BusinessError(409, "INVALID_STATE", "请结课后保存智能报告")
    row = db.scalar(select(ReportRow).where(ReportRow.lesson_id == lesson.id)
                    .order_by(ReportRow.generated_at.desc(), ReportRow.id.desc()).limit(1))
    if row:
        row.content = draft.content.model_dump(mode="json")
        row.statistics = [r.model_dump(mode="json") for r in draft.statistics]
        row.references = [r.model_dump(mode="json") for r in draft.references]
        row.source_plan_version = lesson.plan_version
        row.source_record_version = lesson.record_version
        row.revision += 1
        db.flush()
        return to_dto(db, row)
    row = ReportRow(
        id=str(uuid4()),
        lesson_id=lesson.id,
        client_request_id=job_id,
        revision=1,
        status="draft",
        authoring_mode="agent",
        source_plan_version=lesson.plan_version,
        source_record_version=lesson.record_version,
        content=draft.content.model_dump(mode="json"),
        statistics=[r.model_dump(mode="json") for r in draft.statistics],
        references=[r.model_dump(mode="json") for r in draft.references],
        generated_at=datetime.now(UTC),
        confirmed_at=None,
    )
    db.add(row)
    db.flush()
    return to_dto(db, row)


def create(db: Session, lesson_id: str, body: TeacherReportCreate, statistics) -> Report:
    lesson = lessons.get(db, lesson_id, lock=True)
    existing = db.scalar(
        select(ReportRow).where(
            ReportRow.lesson_id == lesson_id, ReportRow.client_request_id == body.client_request_id
        )
    )
    if existing:
        if existing.revision == 1 and (
            existing.content != body.content.model_dump(mode="json")
        ):
            raise BusinessError(409, "REQUEST_CONFLICT", "同一报告提交标识不能用于不同内容")
        return to_dto(db, existing)
    current = db.scalar(select(ReportRow).where(ReportRow.lesson_id == lesson_id)
                        .order_by(ReportRow.generated_at.desc(), ReportRow.id.desc()).limit(1))
    if current:
        raise BusinessError(409, "REPORT_EXISTS", "本课已有报告，请打开原报告后保存")
    if lesson.status != "completed":
        raise BusinessError(409, "INVALID_STATE", "结课后可以保存课堂报告，课中请先保存速记")
    row = ReportRow(
        id=str(uuid4()),
        lesson_id=lesson_id,
        client_request_id=body.client_request_id,
        revision=1,
        status="draft",
        authoring_mode="teacher",
        source_plan_version=lesson.plan_version,
        source_record_version=lesson.record_version,
        content=body.content.model_dump(mode="json"),
        statistics=[r.model_dump(mode="json") for r in statistics.rows] if statistics else [],
        references=[],
        generated_at=datetime.now(UTC),
        confirmed_at=None,
    )
    db.add(row)
    db.flush()
    return to_dto(db, row)


def editable(db: Session, report_id: str, revision: int):
    initial = get(db, report_id)
    lesson = lessons.get(db, initial.lesson_id, lock=True)
    row = db.scalar(
        select(ReportRow)
        .where(ReportRow.id == report_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return lesson, row


def update(db: Session, report_id: str, body: ReportPatch) -> Report:
    lesson, row = editable(db, report_id, body.expected_revision)
    if row.revision != body.expected_revision:
        if (
            row.revision == body.expected_revision + 1
            and row.content == body.content.model_dump(mode="json")
        ):
            return to_dto(db, row)
        raise BusinessError(409, "VERSION_CONFLICT", "报告已更新，请重新读取后再操作")
    row.content = body.content.model_dump(mode="json")
    row.source_plan_version = lesson.plan_version
    row.source_record_version = lesson.record_version
    row.revision += 1
    db.flush()
    return to_dto(db, row)


def act(db: Session, report_id: str, body: ReportAction) -> Report:
    lesson, row = editable(db, report_id, body.expected_revision)
    desired = "confirmed" if body.action == "confirm" else "draft"
    if row.revision != body.expected_revision:
        if row.revision == body.expected_revision + 1 and row.status == desired:
            return to_dto(db, row)
        raise BusinessError(409, "VERSION_CONFLICT", "报告已更新，请重新读取后再操作")
    if body.action == "confirm":
        row.status = "confirmed"
        row.confirmed_at = datetime.now(UTC)
    else:
        row.status = "draft"
        row.confirmed_at = None
    row.revision += 1
    db.flush()
    return to_dto(db, row)


def choices(db, student_ids, owner_id):
    from classroom_contracts.planned import ReportChoice

    from classroom_api.lessons.models import LessonRow

    result = []
    seen_lessons = set()
    for report, lesson in db.execute(
        select(ReportRow, LessonRow)
        .join(LessonRow, ReportRow.lesson_id == LessonRow.id)
        .where(LessonRow.owner_id == owner_id)
        .order_by(ReportRow.generated_at.desc(), ReportRow.id.desc())
    ):
        if lesson.id in seen_lessons:
            continue
        seen_lessons.add(lesson.id)
        value = to_dto(db, report)
        if set(lesson.student_ids) <= set(student_ids):
            result.append(
                ReportChoice(
                    **ReportSummary.model_validate(value.model_dump()).model_dump(),
                    lesson_title=lesson.title,
                    student_ids=lesson.student_ids,
                )
            )
    return result
