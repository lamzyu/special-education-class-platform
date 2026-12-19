"""Build and validate student material candidates for a confirmed lesson version."""

from classroom_api.assets.service import IMAGE_TYPES
from classroom_api.assets.service import get as get_asset
from classroom_api.errors import BusinessError
from classroom_api.lessons.service import get as get_lesson
from classroom_contracts.agent import StudentMaterialsParams, StudentMaterialsRequest
from classroom_contracts.http import StudentMaterialSelection
from classroom_contracts.models import Lesson
from classroom_contracts.student_materials import (
    MaterialActivityInput,
    MaterialAssetInput,
    MaterialPlanInput,
    MaterialStepInput,
    MaterialSupportInput,
    MaterialTargetInput,
    MaterialTaskInput,
    StudentMaterialCandidate,
)
from sqlalchemy.orm import Session


def build_request(
    db: Session, job_id: str, lesson: Lesson, params: StudentMaterialsParams,
) -> StudentMaterialsRequest:
    if lesson.status != "ready" or lesson.plan is None:
        raise BusinessError(409, "INVALID_STATE", "请先确认整份教案，再生成学生材料")
    if lesson.plan_version != params.expected_plan_version:
        raise BusinessError(409, "VERSION_CONFLICT", "教案已更新，请刷新后重新生成学生材料")
    material_names = {material.id: material.name for material in lesson.available_materials}
    owner_id = get_lesson(db, lesson.id).owner_id
    asset_ids = dict.fromkeys(material.asset_id for material in lesson.available_materials if material.asset_id)
    assets = []
    for asset_id in asset_ids:
        asset = get_asset(db, asset_id, owner_id=owner_id)
        if asset.mime_type in IMAGE_TYPES:
            assets.append(MaterialAssetInput(asset_id=asset.id, name=asset.name, alt=asset.alt))
    allowed_assets = {asset.asset_id for asset in assets}

    plan = MaterialPlanInput(
        title=lesson.plan.title, goals=lesson.plan.goals,
        teaching_materials=lesson.plan.teaching_materials, student_context=lesson.plan.student_context,
        teaching_focus=lesson.plan.teaching_focus,
        teaching_approach=lesson.plan.teaching_approach,
        activities=[
            MaterialActivityInput(
                title=activity.title,
                tasks=[
                    MaterialTaskInput(
                        id=task.id, title=task.title, objective=task.objective, practice_format=task.practice_format,
                        materials=[material_names[id] for id in task.material_ids],
                        steps=[
                            MaterialStepInput(
                                instruction=step.instruction,
                                expected_response=step.expected_response,
                                completion_criterion=step.completion_criterion,
                            )
                            for step in task.steps
                        ],
                        student_targets=[
                            MaterialTargetInput(
                                accepted_response_modes=target.accepted_response_modes,
                                completion_criterion=target.completion_criterion,
                                routine_support_ids=target.routine_support_ids,
                                adaptation_note=target.adaptation_note,
                            )
                            for target in task.student_targets
                        ],
                    )
                    for task in activity.tasks
                ],
            )
            for activity in lesson.plan.activities
        ],
        supports=[
            MaterialSupportInput(
                id=support.id, type=support.type, description=support.description,
                asset_id=support.asset_id if support.asset_id in allowed_assets else None,
            )
            for support in lesson.plan.supports
        ],
    )
    return StudentMaterialsRequest(
        contract_version="1.0", operation="student_materials", request_id=job_id,
        plan_version=lesson.plan_version, plan=plan, available_assets=assets,
    )


def select_materials(
    candidates: list[StudentMaterialCandidate], selections: list[StudentMaterialSelection],
) -> list[StudentMaterialCandidate]:
    indexes = {item.index for item in selections}
    if len(candidates) != 3 or indexes != set(range(3)) or len(selections) != 3:
        raise BusinessError(422, "INVALID_ARGUMENT", "请保存完整的三部分学生材料")
    chosen = [
        StudentMaterialCandidate.model_validate({
            **candidates[item.index].model_dump(),
            **item.model_dump(exclude={"index"}, exclude_unset=True),
        })
        for item in sorted(selections, key=lambda item: item.index)
    ]
    if sorted(str(item.section) for item in chosen) != ["checklist", "steps", "visual_schedule"]:
        raise BusinessError(422, "INVALID_ARGUMENT", "学生材料应包含完整的三个板块")
    if any(block.type == "image" for item in chosen if item.section == "visual_schedule" for block in item.blocks):
        raise BusinessError(422, "INVALID_ARGUMENT", "视觉日程暂不支持图片")
    return chosen
