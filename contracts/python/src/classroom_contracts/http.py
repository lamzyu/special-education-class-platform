"""A-owned HTTP DTOs: implemented preparation chain only."""

from datetime import date
from typing import Annotated, Generic, Literal, TypeVar

from pydantic import AwareDatetime, Field, model_validator

from .agent import (
    AdjustParams,
    AgentResult,
    Answer,
    PrepareParams,
    Question,
    ReportParams,
    ReviseParams,
    StudentMaterialsParams,
)
from .enums import CommunicationMode, JobStatus, LessonStatus, Operation
from .models import (
    DTO,
    Error,
    Id,
    InputDTO,
    LessonPlan,
    NonNegative,
    Positive,
)
from .student_materials import MaterialBlocks, MaterialTitle

T = TypeVar("T")


class Envelope(DTO, Generic[T]):
    data: T | None
    error: Error | None = None


class Items(DTO, Generic[T]):
    items: list[T]


class Empty(InputDTO):
    pass


class Ok(DTO):
    ok: bool


class User(DTO):
    id: Id
    name: str


class UserData(DTO):
    user: User


class LoginInput(InputDTO):
    username: str
    password: str


class GoalInput(InputDTO):
    id: Id | None = None
    description: Annotated[str, Field(min_length=1)]
    criterion: str | None = None


class SupportStrategyInput(InputDTO):
    id: Id | None = None
    description: Annotated[str, Field(min_length=1)]
    trigger: str = ""

class BasicInfoInput(InputDTO):
    birth_date: date | None = None
    grade: str = ""
    guardian: str = ""

class SensitiveInfoInput(InputDTO):
    diagnosis: str | None = None
    disability_category: str | None = None


class StudentCreate(InputDTO):
    name: Annotated[str, Field(min_length=1)]
    communication_modes: list[CommunicationMode]
    goals: list[GoalInput]
    observed_abilities: list[str]
    usual_supports: list[str]
    interests: list[str]
    notes: str
    support_strategies: list[SupportStrategyInput] = Field(default_factory=list)
    basic_info: BasicInfoInput = Field(default_factory=BasicInfoInput)
    sensitive: SensitiveInfoInput = Field(default_factory=SensitiveInfoInput)


class PatchInput(InputDTO):
    @model_validator(mode="after")
    def no_explicit_null(self):
        if any(getattr(self, name) is None for name in self.model_fields_set):
            raise ValueError("本接口可更新字段不接受null；省略表示保留")
        return self


class StudentPatch(PatchInput):
    expected_revision: Positive
    name: Annotated[str, Field(min_length=1)] | None = None
    communication_modes: list[CommunicationMode] | None = None
    goals: list[GoalInput] | None = None
    observed_abilities: list[str] | None = None
    usual_supports: list[str] | None = None
    interests: list[str] | None = None
    notes: str | None = None
    support_strategies: list[SupportStrategyInput] | None = None
    basic_info: BasicInfoInput | None = None
    sensitive: SensitiveInfoInput | None = None


class MaterialInput(InputDTO):
    id: Id | None = None
    name: Annotated[str, Field(min_length=1)]
    quantity: NonNegative | None = None
    asset_id: Id | None = None


class LessonCreate(InputDTO):
    title: Annotated[str, Field(min_length=1)]
    student_ids: Annotated[list[Id], Field(min_length=1)]
    planned_duration_min: Positive
    available_materials: list[MaterialInput]
    previous_report_ids: list[Id]


class LessonPatch(PatchInput):
    expected_plan_version: NonNegative
    title: Annotated[str, Field(min_length=1)] | None = None
    student_ids: Annotated[list[Id], Field(min_length=1)] | None = None
    planned_duration_min: Positive | None = None
    available_materials: list[MaterialInput] | None = None
    previous_report_ids: list[Id] | None = None
    plan: LessonPlan | None = None


class PlanInput(InputDTO):
    expected_plan_version: NonNegative
    plan: LessonPlan


class LessonCopy(InputDTO):
    client_request_id: Id
    expected_plan_version: NonNegative
    title: Annotated[str, Field(min_length=1, max_length=200)]


class LessonSummary(DTO):
    id: Id
    title: str
    status: LessonStatus
    updated_at: AwareDatetime


class JobCreate(InputDTO):
    client_request_id: Id
    operation: Literal["prepare"]
    params: PrepareParams


class AdjustJobCreate(InputDTO):
    client_request_id: Id
    operation: Literal["adjust"]
    params: AdjustParams


class ReportJobCreate(InputDTO):
    client_request_id: Id
    operation: Literal["report"]
    params: ReportParams


class ReviseJobCreate(InputDTO):
    client_request_id: Id
    operation: Literal["revise"]
    params: ReviseParams


class StudentMaterialsJobCreate(InputDTO):
    client_request_id: Id
    operation: Literal["student_materials"]
    params: StudentMaterialsParams


AgentJobCreate = Annotated[
    JobCreate | AdjustJobCreate | ReportJobCreate | ReviseJobCreate | StudentMaterialsJobCreate,
    Field(discriminator="operation"),
]


class AppliedResource(DTO):
    type: Literal["lesson", "report", "student_materials"]
    id: Id
    plan_version: int | None = None


class AgentStatus(DTO):
    provider: Literal["mock", "agentarts", "unavailable"]
    configured: bool
    preparation_domains: dict[str, bool] = Field(default_factory=dict)
    preparation_provider: Literal["mock", "agentarts", "unavailable"] = "unavailable"
    student_materials_configured: bool = False


class AppliedData(DTO):
    applied_resource: AppliedResource


class VariationTarget(DTO):
    task_id: Id
    step_id: Id
    display_revision: NonNegative


class AiJob(DTO):
    variation_target: VariationTarget | None = None
    id: Id
    client_request_id: Id
    revision: Positive
    lesson_id: Id
    operation: Operation
    status: JobStatus
    base_plan_version: NonNegative
    base_record_version: NonNegative
    questions: list[Question]
    answers: list[Answer]
    result: AgentResult | None
    error: Error | None
    applied_resource: AppliedResource | None
    domain: str | None = None
    preparation_session_id: Id | None = None
    created_at: AwareDatetime
    updated_at: AwareDatetime


class JobSummary(DTO):
    id: Id
    client_request_id: Id
    revision: Positive
    operation: Operation
    status: JobStatus
    created_at: AwareDatetime
    updated_at: AwareDatetime
    applied_resource: AppliedResource | None
    domain: str | None = None
    preparation_session_id: Id | None = None


class StudentMaterialSelection(PatchInput):
    index: NonNegative
    title: MaterialTitle | None = None
    blocks: MaterialBlocks | None = None


class ApplyJob(InputDTO):
    plan: LessonPlan | None = None
    student_materials: Annotated[list[StudentMaterialSelection], Field(min_length=1)] | None = None

    @model_validator(mode="after")
    def one_result_type(self):
        if self.plan is not None and self.student_materials is not None:
            raise ValueError("每次只可保存一种生成结果")
        return self
