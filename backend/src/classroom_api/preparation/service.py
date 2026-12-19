import hashlib
import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from classroom_contracts.models import Error
from classroom_contracts.preparation import (
    PreparationAgentRequest,
    PreparationAgentResponse,
    PreparationBrief,
    PreparationDraft,
    PreparationInputs,
    PreparationInteraction,
    PreparationInteractionInput,
    PreparationMessage,
    PreparationSession,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from classroom_api.auth.access import owned_lesson
from classroom_api.errors import BusinessError
from classroom_api.lessons.service import get as get_lesson
from classroom_api.lessons.service import to_dto as lesson_dto
from classroom_api.reports.queries import get_previous
from classroom_api.reports.service import to_dto as report_dto
from classroom_api.student_privacy import redact_request
from classroom_api.students.service import get_many

from .models import PreparationInteractionRow, PreparationSessionRow


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def get_owned(db: Session, session_id: str, user_id: str, *, lock=False) -> PreparationSessionRow:
    query = select(PreparationSessionRow).where(PreparationSessionRow.id == session_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    row = db.scalar(query)
    if row is None:
        raise BusinessError(404, "NOT_FOUND", "备课会话不存在")
    owned_lesson(db, row.lesson_id, user_id)
    return row


def background(db: Session, row: PreparationSessionRow):
    lesson = get_lesson(db, row.lesson_id)
    students = get_many(db, lesson.student_ids)
    lesson_data = lesson_dto(lesson)
    return lesson_data, students, digest(row.inputs)


def expire(db: Session, row: PreparationSessionRow):
    if not row.active_interaction_id:
        return
    interaction = db.get(PreparationInteractionRow, row.active_interaction_id)
    if interaction and interaction.status == "pending" and interaction.deadline <= datetime.now(UTC):
        interaction.status = "failed"
        interaction.response = {"error": {"code": "PREPARATION_INTERRUPTED",
                                          "message": "本次请求已中断，请重试", "fields": []}}
        row.active_interaction_id = None
        row.revision += 1
        row.updated_at = datetime.now(UTC)


def dto(db: Session, row: PreparationSessionRow) -> PreparationSession:
    expire(db, row)
    interactions = db.scalars(
        select(PreparationInteractionRow).where(PreparationInteractionRow.session_id == row.id)
        .order_by(PreparationInteractionRow.created_at, PreparationInteractionRow.id)
    )
    return PreparationSession(
        id=row.id, lesson_id=row.lesson_id, domain=row.domain, revision=row.revision,
        inputs=PreparationInputs.model_validate(row.inputs),
        draft=PreparationDraft.model_validate(row.draft or {}),
        brief=PreparationBrief.model_validate(row.brief) if row.brief else None,
        brief_revision=row.brief_revision, confirmed_revision=row.confirmed_revision,
        context_changed=False,
        interactions=[PreparationInteraction(
            id=item.id, request_id=item.request_id, stage=item.stage, message=item.message,
            status=item.status, reply=(item.response or {}).get("message"),
            error=Error.model_validate(item.response["error"]) if (item.response or {}).get("error") else None,
        ) for item in interactions],
    )


def check_editable(row: PreparationSessionRow, revision: int):
    if row.revision != revision:
        raise BusinessError(409, "VERSION_CONFLICT", "备课内容已更新，请重新读取")
    if row.active_interaction_id:
        raise BusinessError(409, "PREPARATION_RUNNING", "请等待当前备课请求完成")


def invalidate(row: PreparationSessionRow):
    row.confirmed_revision = None
    row.brief = None
    row.context_hash = None


def check_confirmed(db: Session, row: PreparationSessionRow, brief_revision: int):
    expire(db, row)
    if row.active_interaction_id:
        raise BusinessError(409, "PREPARATION_RUNNING", "请等待当前备课请求完成")
    if not row.brief or row.confirmed_revision != brief_revision or row.brief_revision != brief_revision:
        raise BusinessError(409, "PREPARATION_UNCONFIRMED", "请先确认最新教学摘要")


def start(db: Session, row: PreparationSessionRow, body: PreparationInteractionInput):
    expire(db, row)
    signature_data = {"stage": body.stage, "message": body.message}
    if body.brief is not None:
        signature_data["brief"] = body.brief.model_dump(mode="json")
    signature = digest(signature_data)
    existing = db.scalar(select(PreparationInteractionRow).where(
        PreparationInteractionRow.session_id == row.id, PreparationInteractionRow.request_id == body.request_id
    ))
    if existing:
        if existing.fingerprint != signature:
            raise BusinessError(409, "REQUEST_CONFLICT", "同一请求标识不能用于不同内容")
        return existing, None
    check_editable(row, body.expected_revision)
    if row.confirmed_revision is not None:
        raise BusinessError(409, "INVALID_STATE", "教学摘要已确认，请开始新一轮备课")
    lesson, students, context_hash = background(db, row)
    if body.brief is not None and row.brief is None:
        raise BusinessError(409, "PREPARATION_CONTEXT_CHANGED", "课程或学生资料已变化，请重新整理摘要")
    entries = list(db.scalars(
        select(PreparationInteractionRow).where(
            PreparationInteractionRow.session_id == row.id,
            PreparationInteractionRow.stage == "chat",
            PreparationInteractionRow.status == "succeeded",
        ).order_by(PreparationInteractionRow.created_at, PreparationInteractionRow.id)
    ))
    if len(entries) >= 50 and body.stage == "chat":
        raise BusinessError(422, "PREPARATION_TOO_LONG", "对话已较长，请先整理教学内容")
    messages = []
    for entry in entries:
        messages.extend([PreparationMessage(role="teacher", text=entry.message),
                         PreparationMessage(role="agent", text=entry.response["message"])])
    if body.stage == "chat":
        messages.append(PreparationMessage(role="teacher", text=body.message))
        row.draft = {**(row.draft or {}), "chat": ""}
    attempt_id = str(uuid4())
    request = PreparationAgentRequest(request_id=body.request_id, domain=row.domain, stage=body.stage,
                                      lesson=lesson, students=students, inputs=PreparationInputs.model_validate(
                                          row.inputs), messages=messages, brief=body.brief,
                                      previous_reports=[report_dto(db, item) for item in
                                                        get_previous(db, lesson.previous_report_ids)])
    request = redact_request(request)
    interaction = PreparationInteractionRow(
        id=str(uuid4()), session_id=row.id, request_id=body.request_id, stage=body.stage,
        message=body.message, fingerprint=signature, status="pending", attempt_id=attempt_id,
        context_hash=context_hash, request_snapshot=request.model_dump(mode="json"),
        deadline=datetime.now(UTC) + timedelta(seconds=240), response=None, created_at=datetime.now(UTC),
    )
    db.add(interaction)
    row.active_interaction_id = interaction.id
    if body.stage == "chat":
        invalidate(row)
    row.revision += 1
    row.updated_at = datetime.now(UTC)
    db.flush()
    return interaction, (attempt_id, context_hash, request)


def finish(db: Session, interaction_id: str, attempt_id: str, context_hash: str,
           response: PreparationAgentResponse):
    interaction = db.get(PreparationInteractionRow, interaction_id)
    if interaction is None:
        return
    row = db.scalar(select(PreparationSessionRow).where(
        PreparationSessionRow.id == interaction.session_id).with_for_update())
    interaction = db.scalar(select(PreparationInteractionRow).where(
        PreparationInteractionRow.id == interaction_id).with_for_update().execution_options(populate_existing=True))
    if row.active_interaction_id != interaction.id or interaction.attempt_id != attempt_id or interaction.status != "pending":
        return
    interaction.status = response.status
    interaction.response = response.model_dump(mode="json")
    if response.status == "succeeded" and response.stage == "summarize":
        original = interaction.request_snapshot.get("brief")
        if original is not None:
            result = response.brief.model_dump()
            for key, value in original.items():
                if value.strip() or key == "unknowns":
                    result[key] = value
            response.brief = PreparationBrief.model_validate(result)
            interaction.response = response.model_dump(mode="json")
        row.brief = response.brief.model_dump(mode="json")
        row.draft = {**(row.draft or {}), "brief": None}
        row.brief_revision += 1
        row.confirmed_revision = None
        row.context_hash = context_hash
    row.active_interaction_id = None
    row.revision += 1
    row.updated_at = datetime.now(UTC)
