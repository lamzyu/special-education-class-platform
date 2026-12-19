import asyncio
import logging
from datetime import UTC, datetime

import httpx
from classroom_api.errors import BusinessError
from classroom_api.lessons.service import validate_assets
from classroom_api.lessons.validation import check_plan
from classroom_api.student_privacy import redact_request
from classroom_contracts.agent import AgentRequest
from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from . import client as agent_client
from .models import JobRow

log = logging.getLogger(__name__)


def recover_interrupted(sessions: sessionmaker):
    with sessions.begin() as db:
        for row in db.scalars(select(JobRow).where(JobRow.status == "running")):
            row.status = "failed"
            row.error = {
                "code": "EXECUTION_INTERRUPTED",
                "message": "服务重启中断了生成，请重新发起",
                "fields": [],
            }
            row.updated_at = datetime.now(UTC)
            row.revision += 1


def claim(sessions: sessionmaker) -> tuple[str, dict, int] | None:
    with sessions.begin() as db:
        row = db.scalar(
            select(JobRow)
            .where(JobRow.status == "queued")
            .order_by(JobRow.created_at)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if row is None:
            return None
        row.status = "running"
        row.updated_at = datetime.now(UTC)
        return row.id, row.input_snapshot, row.revision


async def consume(sessions: sessionmaker, client: httpx.AsyncClient, stop: asyncio.Event):
    """One process, one consumer. No transaction is held across the HTTP request."""
    while not stop.is_set():
        job = claim(sessions)
        if job is None:
            try:
                await asyncio.wait_for(stop.wait(), timeout=0.5)
            except TimeoutError:
                pass
            continue
        id, snapshot, revision = job
        request = None
        try:
            request = TypeAdapter(AgentRequest).validate_python(snapshot)
            if request.operation == "revise":
                response = agent_client.failure(id, "REGENERATION_REQUIRED", "请重新生成整份教案")
            else:
                response = await agent_client.run(client, redact_request(request))
            if (request.operation == "prepare" and request.params.preparation_ref
                    and response.status == "succeeded"):
                try:
                    plan = response.result.data
                    plan.resources = [resource for resource in plan.resources if resource.audience != "student"]
                    check_plan(plan, request.lesson, request.students, allow_draft=True)
                    allowed = {m.asset_id for m in request.lesson.available_materials if m.asset_id}
                    blocks = [b for a in plan.activities for t in a.tasks for step in t.steps for b in step.display_blocks]
                    blocks += [b for resource in plan.resources for b in resource.blocks]
                    referenced = {b.asset_id for b in blocks if b.type == "image"}
                    referenced.update(s.asset_id for s in plan.supports if s.asset_id)
                    if not referenced <= allowed:
                        raise BusinessError(422, "INVALID_ARGUMENT", "图片必须来自课程已有材料")
                    with sessions.begin() as db:
                        validate_assets(db, plan, request.lesson)
                except BusinessError as exc:
                    response = agent_client.failure(id, "AGENT_OUTPUT_INVALID", f"生成的教案未通过校验：{exc.message}")
        except Exception:
            log.exception("worker error job_id=%s", id)
            response = agent_client.failure(id, "INTERNAL_ERROR", "生成任务执行异常，请按job_id查看A日志")
        with sessions.begin() as db:
            is_adjust = request is not None and request.operation == "adjust"
            preview = is_adjust and request.params.action == "practice_variation"
            if is_adjust and not preview:
                from classroom_api.lessons import service as lesson_service
                from classroom_api.lessons.adjustments import apply as apply_adjustment
                lesson = lesson_service.get(db, request.lesson.id, lock=True)
            row = db.scalar(select(JobRow).where(JobRow.id == id).with_for_update())
            if row is None or row.status != "running" or row.revision != revision:
                continue
            if preview and response.status == "succeeded":
                from classroom_api.lessons.adjustments import validate_proposal
                try:
                    validate_proposal(request.params, response.result.data)
                except BusinessError as exc:
                    response = agent_client.failure(id, exc.code, exc.message)
            elif is_adjust and response.status == "succeeded":
                try:
                    if lesson.plan_version != row.base_plan_version:
                        raise BusinessError(409, "VERSION_CONFLICT", "教案已变化，请重新调整")
                    apply_adjustment(db, lesson, id, request.params, response.result.data,
                                     request.lesson.execution.display_revision)
                    row.applied_resource = {"type": "lesson", "id": lesson.id}
                except BusinessError as exc:
                    response = agent_client.failure(id, exc.code, exc.message)
            row.status = response.status
            row.questions = [question.model_dump(mode="json") for question in response.questions]
            row.result = response.result.model_dump(mode="json") if response.result else None
            row.error = response.error.model_dump() if response.error else None
            row.updated_at = datetime.now(UTC)
            row.revision += 1
        log.info("agent completed job_id=%s status=%s", id, response.status)
