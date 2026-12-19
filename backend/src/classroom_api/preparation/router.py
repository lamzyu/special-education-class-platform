import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
from classroom_contracts.http import Envelope
from classroom_contracts.models import Error
from classroom_contracts.preparation import (
    PreparationAgentRequest,
    PreparationAgentResponse,
    PreparationConfirm,
    PreparationDomain,
    PreparationDraftUpdate,
    PreparationInputs,
    PreparationInteractionInput,
    PreparationRetry,
    PreparationSession,
    PreparationUpdate,
)
from fastapi import APIRouter, Depends, Request
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from classroom_api.auth.access import owned_lesson
from classroom_api.auth.service import require_user
from classroom_api.db import get_db
from classroom_api.errors import BusinessError
from classroom_api.student_privacy import redact_request

from . import service
from .models import PreparationInteractionRow, PreparationSessionRow

router = APIRouter(tags=["preparation"])


@router.put("/lessons/{id}/preparation/{domain}", response_model=Envelope[PreparationSession])
def open_session(id: str, domain: PreparationDomain, db: Session = Depends(get_db),
                 user=Depends(require_user)):
    from classroom_api.lessons.service import get

    owned_lesson(db, id, user.id)
    lesson = get(db, id, lock=True)
    row = db.scalar(select(PreparationSessionRow).where(
        PreparationSessionRow.lesson_id == id, PreparationSessionRow.domain == domain
    ).order_by(PreparationSessionRow.updated_at.desc(), PreparationSessionRow.id.desc()).limit(1).with_for_update())
    if row is None:
        if lesson.status != "draft":
            raise BusinessError(409, "INVALID_STATE", "请在备课阶段创建会话")
        row = PreparationSessionRow(id=str(uuid4()), lesson_id=id, domain=domain, revision=1,
                                    inputs=PreparationInputs().model_dump(), brief=None,
                                    brief_revision=0, confirmed_revision=None,
                                    context_hash=None, active_interaction_id=None, updated_at=datetime.now(UTC))
        db.add(row)
        db.flush()
    return Envelope(data=service.dto(db, row))


@router.post("/preparation/{session_id}/restart", response_model=Envelope[PreparationSession])
def restart(session_id: str, db: Session = Depends(get_db), user=Depends(require_user)):
    previous = service.get_owned(db, session_id, user.id, lock=True)
    if owned_lesson(db, previous.lesson_id, user.id).status != "draft":
        raise BusinessError(409, "INVALID_STATE", "请在备课阶段开始新一轮备课")
    row = PreparationSessionRow(
        id=str(uuid4()), lesson_id=previous.lesson_id, domain=previous.domain, revision=1,
        inputs=PreparationInputs().model_dump(), brief=None, brief_revision=0,
        confirmed_revision=None, context_hash=None, active_interaction_id=None, updated_at=datetime.now(UTC),
    )
    db.add(row)
    db.flush()
    return Envelope(data=service.dto(db, row))


@router.get("/preparation/{session_id}", response_model=Envelope[PreparationSession])
def read_session(session_id: str, db: Session = Depends(get_db), user=Depends(require_user)):
    return Envelope(data=service.dto(db, service.get_owned(db, session_id, user.id, lock=True)))


@router.patch("/preparation/{session_id}", response_model=Envelope[PreparationSession])
def update_session(session_id: str, body: PreparationUpdate, db: Session = Depends(get_db),
                   user=Depends(require_user)):
    row = service.get_owned(db, session_id, user.id, lock=True)
    service.expire(db, row)
    service.check_editable(row, body.expected_revision)
    if owned_lesson(db, row.lesson_id, user.id).status != "draft":
        raise BusinessError(409, "INVALID_STATE", "当前课程不能修改备课内容")
    if row.confirmed_revision is not None:
        raise BusinessError(409, "INVALID_STATE", "教学摘要已确认，请开始新一轮备课")
    value = body.inputs.model_dump(mode="json")
    if value != row.inputs:
        row.inputs = value
        service.invalidate(row)
        row.revision += 1
        row.updated_at = datetime.now(UTC)
    return Envelope(data=service.dto(db, row))


@router.put("/preparation/{session_id}/draft", response_model=Envelope[PreparationSession])
def save_draft(session_id: str, body: PreparationDraftUpdate, db: Session = Depends(get_db),
               user=Depends(require_user)):
    row = service.get_owned(db, session_id, user.id, lock=True)
    service.check_editable(row, body.expected_revision)
    if row.confirmed_revision is not None:
        raise BusinessError(409, "INVALID_STATE", "教学摘要已确认，请开始新一轮备课")
    row.draft = body.draft.model_dump(mode="json")
    row.revision += 1
    row.updated_at = datetime.now(UTC)
    return Envelope(data=service.dto(db, row))


@router.put("/preparation/{session_id}/brief", response_model=Envelope[PreparationSession])
def confirm_brief(session_id: str, body: PreparationConfirm, db: Session = Depends(get_db),
                  user=Depends(require_user)):
    row = service.get_owned(db, session_id, user.id, lock=True)
    service.expire(db, row)
    service.check_editable(row, body.expected_revision)
    if owned_lesson(db, row.lesson_id, user.id).status != "draft":
        raise BusinessError(409, "INVALID_STATE", "当前课程不能确认摘要")
    if row.confirmed_revision is not None:
        raise BusinessError(409, "INVALID_STATE", "教学摘要已确认，请开始新一轮备课")
    if not row.brief:
        raise BusinessError(409, "PREPARATION_UNCONFIRMED", "请先整理教学摘要")
    if not body.brief.goals.strip():
        raise BusinessError(422, "INVALID_ARGUMENT", "请填写课程目标", ["brief.goals"])
    row.brief = body.brief.model_dump(mode="json")
    row.draft = {}
    row.brief_revision += 1
    row.confirmed_revision = row.brief_revision
    row.revision += 1
    row.updated_at = datetime.now(UTC)
    return Envelope(data=service.dto(db, row))


async def invoke(request: Request, agent_request: PreparationAgentRequest) -> PreparationAgentResponse:
    try:
        response = await request.app.state.teaching_client.post(
            "/internal/v1/preparation-runs", json=redact_request(agent_request).model_dump(mode="json")
        )
        response.raise_for_status()
        result = PreparationAgentResponse.model_validate(response.json())
        if (result.request_id, result.domain, result.stage) != (
            agent_request.request_id, agent_request.domain, agent_request.stage
        ):
            raise ValueError("响应与请求不匹配")
        return result
    except (httpx.HTTPError, ValidationError, ValueError):
        return PreparationAgentResponse(
            protocol_version="preparation.v1", request_id=agent_request.request_id,
            domain=agent_request.domain, stage=agent_request.stage, status="failed",
            error=Error(code="PREPARATION_UNAVAILABLE", message="备课服务暂不可用，请重试", fields=[]),
        )


async def run_interaction(request: Request, session_id: str, user_id: str, interaction_id: str,
                          attempt_id: str, context_hash: str, agent_request: PreparationAgentRequest):
    try:
        result = await invoke(request, agent_request)
    except asyncio.CancelledError:
        result = PreparationAgentResponse(
            protocol_version="preparation.v1", request_id=agent_request.request_id,
            domain=agent_request.domain, stage=agent_request.stage, status="failed",
            error=Error(code="PREPARATION_INTERRUPTED", message="本次请求已中断，请重试", fields=[]),
        )
    with request.app.state.sessions.begin() as db:
        service.finish(db, interaction_id, attempt_id, context_hash, result)
        return service.dto(db, service.get_owned(db, session_id, user_id, lock=True))


@router.post("/preparation/{session_id}/interactions", response_model=Envelope[PreparationSession])
async def interact(session_id: str, body: PreparationInteractionInput, request: Request):
    with request.app.state.sessions.begin() as db:
        user_id = require_user(request, db).id
        row = service.get_owned(db, session_id, user_id, lock=True)
        if owned_lesson(db, row.lesson_id, user_id).status != "draft":
            raise BusinessError(409, "INVALID_STATE", "当前课程不能继续备课")
        interaction, execution = service.start(db, row, body)
        interaction_id = interaction.id
        if execution is None:
            return Envelope(data=service.dto(db, row))
    attempt_id, context_hash, agent_request = execution
    return Envelope(data=await run_interaction(request, session_id, user_id, interaction_id, attempt_id,
                                               context_hash, agent_request))


@router.post("/preparation/{session_id}/interactions/{interaction_id}/retry",
             response_model=Envelope[PreparationSession])
async def retry_interaction(session_id: str, interaction_id: str, body: PreparationRetry, request: Request):
    with request.app.state.sessions.begin() as db:
        user_id = require_user(request, db).id
        row = service.get_owned(db, session_id, user_id, lock=True)
        if owned_lesson(db, row.lesson_id, user_id).status != "draft":
            raise BusinessError(409, "INVALID_STATE", "当前课程不能继续备课")
        service.expire(db, row)
        service.check_editable(row, body.expected_revision)
        interaction = db.get(PreparationInteractionRow, interaction_id)
        if not interaction or interaction.session_id != row.id or interaction.status != "failed":
            raise BusinessError(409, "INVALID_STATE", "当前请求不能重试")
        agent_request = PreparationAgentRequest.model_validate(interaction.request_snapshot)
        _, _, context_hash = service.background(db, row)
        later = db.scalar(select(PreparationInteractionRow.id).where(
            PreparationInteractionRow.session_id == row.id,
            PreparationInteractionRow.created_at > interaction.created_at,
        ).limit(1))
        if row.inputs != agent_request.inputs.model_dump() or later:
            raise BusinessError(409, "PREPARATION_CONTEXT_CHANGED", "备课内容已变化，请重新发起")
        interaction.status = "pending"
        interaction.attempt_id = str(uuid4())
        interaction.deadline = datetime.now(UTC) + timedelta(seconds=240)
        interaction.response = None
        if interaction.stage == "chat":
            service.invalidate(row)
        row.active_interaction_id = interaction.id
        row.revision += 1
        row.updated_at = datetime.now(UTC)
        attempt_id = interaction.attempt_id
    return Envelope(data=await run_interaction(request, session_id, user_id, interaction_id, attempt_id,
                                               context_hash, agent_request))
