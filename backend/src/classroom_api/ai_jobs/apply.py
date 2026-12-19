from datetime import UTC, datetime

from classroom_api.errors import BusinessError
from classroom_api.lessons import service as lessons
from classroom_api.lessons.adjustments import apply as apply_adjustment
from classroom_api.reports.service import save_agent_draft
from classroom_api.student_materials.service import replace as replace_student_materials
from classroom_api.student_materials.service import validate_assets as validate_material_assets
from classroom_contracts.agent import (
    AdjustmentProposal,
    AdjustParams,
    StudentMaterialsResult,
)
from classroom_contracts.http import AppliedResource, ApplyJob
from classroom_contracts.models import LessonPlan, ReportDraft
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import JobRow
from .service import fingerprint, get
from .student_materials import select_materials


def apply_result(db: Session, id: str, body: ApplyJob) -> AppliedResource:
    edited_plan = body.plan
    initial = get(db, id)
    lesson = lessons.get(db, initial.lesson_id, lock=True)
    row = db.scalar(
        select(JobRow).where(JobRow.id == id).with_for_update().execution_options(populate_existing=True)
    )
    if row.operation == "revise":
        raise BusinessError(409, "INVALID_STATE", "请重新生成整份教案")
    materials = body.student_materials
    materials_hash = None
    if materials is not None:
        if row.operation != "student_materials":
            raise BusinessError(422, "INVALID_ARGUMENT", "此操作不接受学生材料")
        materials_hash = fingerprint([
            item.model_dump(mode="json", exclude_unset=True) for item in sorted(materials, key=lambda item: item.index)
        ])
    if row.operation == "student_materials" and materials is None:
        raise BusinessError(422, "INVALID_ARGUMENT", "请至少勾选一份学生材料")
    if row.applied_resource:
        if materials_hash is not None and row.applied_resource.get("materials_hash") != materials_hash:
            raise BusinessError(409, "REQUEST_CONFLICT", "学生材料已保存，提交的内容不同")
        if edited_plan is not None and row.applied_resource.get("plan_hash") != fingerprint(
            edited_plan.model_dump(mode="json")
        ):
            raise BusinessError(409, "REQUEST_CONFLICT", "结果已采用，提交的教案内容不同")
        return AppliedResource.model_validate(row.applied_resource)
    if row.status != "succeeded" or not row.result:
        raise BusinessError(409, "INVALID_STATE", "仅可采用已成功生成的结果")
    if row.operation == "adjust" and row.params["action"] != "practice_variation":
        raise BusinessError(409, "INVALID_STATE", "课中调整须重新生成后自动更新展示")
    if row.operation == "prepare" and (
        lesson.plan_version, lesson.record_version
    ) != (row.base_plan_version, row.base_record_version):
        raise BusinessError(409, "VERSION_CONFLICT", "生成后课堂资料已变化，请重新生成再采用")
    if row.operation == "prepare":
        ref = (row.input_snapshot.get("params") or {}).get("preparation_ref")
        if ref:
            from classroom_api.preparation.models import PreparationSessionRow
            from classroom_api.preparation.service import check_confirmed
            session = db.scalar(select(PreparationSessionRow).where(
                PreparationSessionRow.id == ref["session_id"],
                PreparationSessionRow.lesson_id == lesson.id,
            ).with_for_update())
            if session is None:
                raise BusinessError(409, "PREPARATION_UNCONFIRMED", "备课会话不存在")
            check_confirmed(db, session, ref["brief_revision"])
    elif edited_plan is not None:
        raise BusinessError(422, "INVALID_ARGUMENT", "此操作不接受编辑后的教案")
    kind, data = row.result["kind"], row.result["data"]
    if row.operation == "prepare" and kind == "plan":
        plan = edited_plan or LessonPlan.model_validate(data)
        lessons.save_plan(db, lesson, row.base_plan_version, plan)
        resource = {"type": "lesson", "id": lesson.id, "plan_version": lesson.plan_version,
                    "plan_hash": fingerprint(plan.model_dump(mode="json"))}
    elif row.operation == "adjust" and kind == "adjustment":
        apply_adjustment(
            db,
            lesson,
            row.id,
            AdjustParams.model_validate(row.params),
            AdjustmentProposal.model_validate(data),
            expected_display_revision=row.input_snapshot["lesson"]["execution"]["display_revision"],
        )
        resource = {"type": "lesson", "id": lesson.id}
    elif row.operation == "report" and kind == "report":
        report = save_agent_draft(db, lesson, row.id, ReportDraft.model_validate(data))
        resource = {"type": "report", "id": report.id}
    elif row.operation == "student_materials" and kind == "student_materials":
        candidates = StudentMaterialsResult.model_validate(row.result).data
        selected = select_materials(candidates, materials)
        validate_material_assets(db, selected, lesson.owner_id)
        saved = replace_student_materials(db, lesson, selected, row.base_plan_version)
        resource = {
            "type": "student_materials", "id": saved.id,
            "materials_hash": materials_hash,
        }
    else:
        raise BusinessError(422, "INVALID_ARGUMENT", "生成结果与操作类型不一致")
    row.applied_resource = resource
    row.revision += 1
    row.updated_at = datetime.now(UTC)
    db.flush()
    return AppliedResource.model_validate(row.applied_resource)
