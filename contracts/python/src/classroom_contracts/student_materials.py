"""Wire format for the workflow that produces candidate student materials."""

from typing import Annotated, Literal

from pydantic import AwareDatetime, Field, StringConstraints, model_validator

from .enums import CommunicationMode, PracticeFormat, ResourceType, SupportType
from .models import DTO, Block, Id, InputDTO, NonNegative

MaterialTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
MaterialBlocks = Annotated[list[Block], Field(min_length=1)]


class Material(InputDTO):
    section: Literal["visual_schedule", "steps", "checklist"] | None = None
    title: str
    type: ResourceType
    scope: Literal["lesson", "task"] = "task"
    blocks: list[Block]


class MaterialSet(DTO):
    id: Id
    lesson_id: Id | None
    lesson_title: str
    source_plan_version: NonNegative | None
    revision: int
    materials: list[Material]
    updated_at: AwareDatetime


class MaterialUpdate(InputDTO):
    expected_revision: int = Field(ge=1)
    materials: Annotated[list[Material], Field(min_length=1)]


class MaterialTargetInput(InputDTO):
    accepted_response_modes: list[CommunicationMode]
    completion_criterion: str
    routine_support_ids: list[Id]
    adaptation_note: str


class MaterialStepInput(InputDTO):
    instruction: str
    expected_response: str
    completion_criterion: str


class MaterialTaskInput(InputDTO):
    id: Id
    title: str
    objective: str
    practice_format: PracticeFormat
    materials: list[str]
    steps: list[MaterialStepInput]
    student_targets: list[MaterialTargetInput]


class MaterialActivityInput(InputDTO):
    title: str
    tasks: list[MaterialTaskInput]


class MaterialSupportInput(InputDTO):
    id: Id
    type: SupportType
    description: str
    asset_id: Id | None = None


class MaterialPlanInput(InputDTO):
    title: str
    goals: str = ""
    teaching_materials: str = ""
    student_context: str = ""
    teaching_focus: str = ""
    teaching_approach: str = ""
    activities: list[MaterialActivityInput]
    supports: list[MaterialSupportInput]


class MaterialAssetInput(InputDTO):
    asset_id: Id
    name: str
    alt: str


class StudentMaterialsInput(InputDTO):
    request_id: Id
    plan_version: NonNegative
    plan: MaterialPlanInput
    available_assets: list[MaterialAssetInput]


class StudentMaterialCandidate(InputDTO):
    section: Literal["visual_schedule", "steps", "checklist"] | None = None
    title: MaterialTitle
    type: Literal["worksheet", "activity_steps"]
    scope: Literal["lesson", "task"] = "task"
    task_ids: list[str] = Field(default_factory=list)
    blocks: MaterialBlocks

class StudentMaterialsOutput(InputDTO):
    protocol_version: Literal["student_materials.v1"]
    request_id: Id
    plan_version: NonNegative
    status: Literal["succeeded", "needs_input"]
    resources: list[StudentMaterialCandidate]
    message: MaterialTitle | None = None

    @model_validator(mode="after")
    def check_status(self):
        if self.status == "needs_input" and (self.resources or self.message is None):
            raise ValueError("需要补充教案时应返回原因和空材料列表")
        if self.status == "succeeded":
            sections = [item.section for item in self.resources]
            if sorted(str(section) for section in sections) != ["checklist", "steps", "visual_schedule"]:
                raise ValueError("学生材料须包含视觉日程、步骤单和检查清单各一份")
            schedule = next(item for item in self.resources if item.section == "visual_schedule")
            if any(block.type == "image" for block in schedule.blocks):
                raise ValueError("视觉日程暂不支持图片")
        return self
