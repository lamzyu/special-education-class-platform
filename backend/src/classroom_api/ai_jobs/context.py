from classroom_api.errors import BusinessError
from classroom_api.lessons.adjustments import listing as list_adjustments
from classroom_api.lessons.history import snapshots
from classroom_api.records.service import listing as list_records
from classroom_api.reports.queries import get_previous
from classroom_api.reports.service import to_dto as report_dto
from classroom_api.student_privacy import redact_request
from classroom_api.students.service import get_many
from classroom_contracts.agent import AdjustRequest, PrepareRequest, ReportRequest
from classroom_contracts.http import AgentJobCreate, JobCreate
from classroom_contracts.models import Lesson, PlanSnapshot, Student
from sqlalchemy import select
from sqlalchemy.orm import Session

from .student_materials import build_request as build_materials_request


def _variation_context(job_id, lesson, params):
    """Use only the selected task and classroom materials, without loading other records."""
    task_id, step_id = params.target_task_ids[0], params.step_ids[0]
    lesson = lesson.model_copy(deep=True)
    lesson.student_ids = []
    lesson.student_snapshots = []
    lesson.previous_report_ids = []
    plan = lesson.plan
    plan.student_context = ""
    plan.student_profile_ids = []
    plan.groups, plan.supports, plan.resources, plan.references = [], [], [], []
    for activity in plan.activities:
        activity.tasks = [task for task in activity.tasks if task.id == task_id]
        activity.participant_ids, activity.group_id = [], None
        for task in activity.tasks:
            task.student_targets, task.participant_ids = [], []
    plan.activities = [activity for activity in plan.activities if activity.tasks]
    state = lesson.execution
    state.task_states = [item for item in state.task_states if item.task_id == task_id]
    state.display_adjustments = [
        item.model_copy(update={"previous_display": None}) for item in state.display_adjustments
        if item.task_id == task_id and item.step_id == step_id
    ]
    return AdjustRequest(
        contract_version="1.0", request_id=job_id, operation="adjust", lesson=lesson, params=params,
        students=[], records=[], plan_snapshots=[], adjustments=[], previous_reports=[], answers=[],
    )


def build_context(db: Session, job_id: str, lesson: Lesson, body: AgentJobCreate, answers=()):
    if body.operation == "student_materials":
        return build_materials_request(db, job_id, lesson, body.params)
    if body.operation == "adjust" and body.params.action == "practice_variation":
        return _variation_context(job_id, lesson, body.params)
    people = (
        [Student.model_validate(s) for s in lesson.student_snapshots]
        if lesson.status in ("in_progress", "completed") and lesson.student_snapshots
        else get_many(db, lesson.student_ids)
    )
    request_type = {
        "prepare": PrepareRequest,
        "adjust": AdjustRequest,
        "report": ReportRequest,
    }[body.operation]
    params = body.params
    if body.operation == "report":
        from classroom_api.lessons.service import get as get_lesson
        count = get_lesson(db, lesson.id).adjustment_click_count
        params = params.model_copy(update={"adjustment_count": count})
        lesson = lesson.model_copy(deep=True)
        lesson.execution.display_adjustments = []
    if body.operation == "prepare" and body.params.preparation_ref:
        from classroom_api.preparation.models import PreparationInteractionRow, PreparationSessionRow
        from classroom_api.preparation.service import check_confirmed
        from classroom_contracts.preparation import PreparationBrief, PreparationInputs

        ref = body.params.preparation_ref
        session = db.scalar(select(PreparationSessionRow).where(
            PreparationSessionRow.id == ref.session_id,
            PreparationSessionRow.lesson_id == lesson.id,
        ).with_for_update())
        if session is None:
            raise BusinessError(404, "NOT_FOUND", "备课会话不存在")
        check_confirmed(db, session, ref.brief_revision)
        summary = db.scalar(select(PreparationInteractionRow).where(
            PreparationInteractionRow.session_id == session.id,
            PreparationInteractionRow.stage == "summarize",
            PreparationInteractionRow.status == "succeeded",
        ).order_by(PreparationInteractionRow.created_at.desc(), PreparationInteractionRow.id.desc()).limit(1))
        if summary:
            people = [Student.model_validate(item) for item in summary.request_snapshot["students"]]
            saved_lesson = summary.request_snapshot["lesson"]
            lesson = lesson.model_copy(update={
                "student_snapshots": [Student.model_validate(item) for item in saved_lesson.get("student_snapshots", [])]
            })
        from classroom_api.preparation.teaching_graph import find_teaching_references

        brief = PreparationBrief.model_validate(session.brief)
        inputs = PreparationInputs.model_validate(session.inputs)
        params = body.params.model_copy(update={
            "domain": session.domain,
            "confirmed_brief": brief,
            "preparation_inputs": inputs,
            "teaching_references": find_teaching_references(session.domain, brief, inputs),
        })
    return redact_request(request_type(
        contract_version="1.0",
        request_id=job_id,
        operation=body.operation,
        lesson=lesson,
        students=people,
        records=list_records(db, lesson.id),
        plan_snapshots=[
            PlanSnapshot.model_validate(
                {
                    "plan_version": row.plan_version,
                    "plan": {
                        **row.plan,
                        "resources": [r for r in row.plan["resources"] if r.get("audience") != "student"],
                    },
                    "student_snapshots": row.student_snapshots,
                    "snapshot_origin": row.snapshot_origin,
                }
            )
            for row in snapshots(db, lesson.id)
        ],
        adjustments=[] if body.operation == "report" else list_adjustments(db, lesson.id),
        previous_reports=[report_dto(db, row) for row in get_previous(db, lesson.previous_report_ids)],
        params=params,
        answers=list(answers),
    ))


def prepare_context(db: Session, job_id: str, lesson: Lesson, body: JobCreate) -> PrepareRequest:
    return build_context(db, job_id, lesson, body)
