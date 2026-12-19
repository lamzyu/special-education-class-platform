"""Apply classroom-only display adjustments and preserve their history."""

from datetime import UTC, datetime
from uuid import uuid4

from classroom_api.errors import BusinessError
from classroom_contracts.agent import AdjustmentProposal, AdjustParams
from classroom_contracts.models import (
    AdjustmentLog, ClassroomDisplayAdjustment, ExecutionState, PreviousPracticeDisplay,
)
from sqlalchemy import select

from .models import AdjustmentRow


def listing(db, lesson_id):
    rows = db.scalars(
        select(AdjustmentRow).where(AdjustmentRow.lesson_id == lesson_id).order_by(AdjustmentRow.applied_at)
    )
    return [AdjustmentLog.model_validate(row.details) for row in rows]


def validate_proposal(params: AdjustParams, proposal: AdjustmentProposal):
    if (params.action not in ("simplify_instruction", "add_demonstration", "practice_variation") or proposal.action != params.action
            or proposal.task_updates or proposal.future_activity_replacement or proposal.resource_updates or proposal.references):
        raise BusinessError(422, "INVALID_ARGUMENT", "课堂调整只能更新当前展示内容")
    if params.action == "add_demonstration":
        if not proposal.demonstration.strip() or proposal.instructions:
            raise BusinessError(422, "INVALID_ARGUMENT", "教师示范内容不完整")
    elif params.action == "practice_variation":
        if len(proposal.instructions) != 1 or not proposal.instructions[0].strip() or proposal.demonstration:
            raise BusinessError(422, "INVALID_ARGUMENT", "请重新生成一条练习")
    elif (not proposal.instructions or any(not text.strip() for text in proposal.instructions)
          or (params.instruction_mode == "simplify" and len(proposal.instructions) != 1)
          or (params.instruction_mode == "split" and len(proposal.instructions) < 2)
          or proposal.demonstration):
        raise BusinessError(422, "INVALID_ARGUMENT", "课堂指令内容不完整")


def apply(db, lesson, job_id: str, params: AdjustParams, proposal: AdjustmentProposal, expected_display_revision=None):
    if lesson.status != "in_progress" or lesson.plan is None:
        raise BusinessError(409, "INVALID_STATE", "课堂已结束，无法调整展示")
    state = ExecutionState.model_validate(lesson.execution)
    if (len(params.target_task_ids) != 1 or len(params.step_ids) != 1
            or state.display_task_id != params.target_task_ids[0]
            or (state.display_step_id is not None and state.display_step_id != params.step_ids[0])
            or (expected_display_revision is not None and state.display_revision != expected_display_revision)):
        raise BusinessError(409, "VERSION_CONFLICT", "课堂展示已变化，请重新调整")
    task = next((t for a in lesson.plan["activities"] for t in a["tasks"] if t["id"] == state.display_task_id), None)
    if not task or params.step_ids[0] not in {s["id"] for s in task["steps"]}:
        raise BusinessError(422, "INVALID_ARGUMENT", "调整的步骤不存在")
    if params.action == "practice_variation" and any(
        item.task_id == state.display_task_id and item.status in ("done", "skipped") for item in state.task_states
    ):
        raise BusinessError(409, "INVALID_STATE", "当前任务已经结束")
    validate_proposal(params, proposal)
    adjustment = next((item for item in state.display_adjustments
                       if item.task_id == params.target_task_ids[0] and item.step_id == params.step_ids[0]), None)
    if adjustment is None:
        adjustment = ClassroomDisplayAdjustment(task_id=params.target_task_ids[0], step_id=params.step_ids[0])
        state.display_adjustments.append(adjustment)
    if params.action == "add_demonstration":
        adjustment.demonstration = proposal.demonstration
    else:
        if params.action == "practice_variation":
            adjustment.previous_display = PreviousPracticeDisplay(
                instructions=adjustment.instructions, demonstration=adjustment.demonstration,
                hint_index=state.display_hint_index,
            )
            adjustment.demonstration = ""
        adjustment.instructions = proposal.instructions
        state.display_hint_index = 0
    state.display_revision += 1
    lesson.execution = state.model_dump(mode="json")
    lesson.updated_at = datetime.now(UTC)
    entry = AdjustmentLog(id=str(uuid4()), job_id=job_id, action=params.action,
                          from_plan_version=lesson.plan_version, to_plan_version=lesson.plan_version,
                          target_task_ids=params.target_task_ids, summary=proposal.summary,
                          applied_at=lesson.updated_at)
    db.add(AdjustmentRow(id=entry.id, lesson_id=lesson.id, job_id=job_id,
                         details=entry.model_dump(mode="json"), applied_at=lesson.updated_at))
    db.flush()
    return entry
