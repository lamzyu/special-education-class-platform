"""Shared protocol for teacher preparation and independently deployed domain agents."""

from typing import Literal

from pydantic import Field, model_validator

from .models import DTO, Error, Id, InputDTO, KnowledgeRef, Lesson, LessonPlan, Report, Student

PreparationDomain = Literal["academic", "life_community", "communication", "reasoning", "arts", "aac"]
PreparationStage = Literal["chat", "summarize", "generate"]


class PreparationInputs(InputDTO):
    description: str = ""
    goals: str = ""
    arrangement: str = ""
    requirements: str = ""
    methods: list[str] = Field(default_factory=list)
    supports: list[str] = Field(default_factory=list)
    textbook: str = ""


class PreparationBrief(InputDTO):
    title: str = ""
    student_context: str = ""
    goals: str = ""
    task_breakdown: str = ""
    activity: str = ""
    requirements: str = ""
    supports: str = ""
    observation: str = ""
    unknowns: str = ""


class PreparationMessage(DTO):
    role: Literal["teacher", "agent"]
    text: str


class PreparationRef(InputDTO):
    session_id: Id
    brief_revision: int = Field(ge=1)


class TeachingReference(InputDTO):
    ability: str
    ability_groups: list[str] = Field(default_factory=list)
    match_type: Literal["direct", "group"] = "direct"
    methods: list[str] = Field(default_factory=list)
    excerpt: str
    source: KnowledgeRef


class PreparationAgentRequest(InputDTO):
    protocol_version: Literal["preparation.v1"] = "preparation.v1"
    request_id: Id
    domain: PreparationDomain
    stage: PreparationStage
    lesson: Lesson
    students: list[Student]
    previous_reports: list[Report] = Field(default_factory=list)
    inputs: PreparationInputs
    messages: list[PreparationMessage] = Field(default_factory=list)
    brief: PreparationBrief | None = None
    teaching_references: list[TeachingReference] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_stage(self):
        if self.stage == "generate" and self.brief is None:
            raise ValueError("生成教案需要已确认的摘要")
        return self


class PreparationAgentResponse(DTO):
    protocol_version: Literal["preparation.v1"]
    request_id: Id
    domain: PreparationDomain
    stage: PreparationStage
    status: Literal["succeeded", "failed"]
    message: str | None = None
    brief: PreparationBrief | None = None
    plan: LessonPlan | None = None
    error: Error | None = None

    @model_validator(mode="after")
    def check_result(self):
        if self.status == "failed":
            if self.error is None or any(x is not None for x in (self.message, self.brief, self.plan)):
                raise ValueError("失败结果必须包含错误")
        else:
            if self.stage == "chat" and self.message is not None and not self.message.strip():
                raise ValueError("对话回复不能为空")
            values = {"chat": self.message, "summarize": self.brief, "generate": self.plan}
            if self.error is not None or values[self.stage] is None or sum(
                x is not None for x in values.values()
            ) != 1:
                raise ValueError("返回内容与备课阶段不匹配")
        return self


class PreparationUpdate(InputDTO):
    expected_revision: int = Field(ge=1)
    inputs: PreparationInputs


class PreparationDraft(InputDTO):
    chat: str = ""
    brief: PreparationBrief | None = None


class PreparationDraftUpdate(InputDTO):
    expected_revision: int = Field(ge=1)
    draft: PreparationDraft


class PreparationInteractionInput(InputDTO):
    request_id: Id
    expected_revision: int = Field(ge=1)
    stage: Literal["chat", "summarize"]
    message: str = Field(default="", max_length=6000)
    brief: PreparationBrief | None = None

    @model_validator(mode="after")
    def validate_message(self):
        if self.stage == "chat" and not self.message.strip():
            raise ValueError("请输入对话内容")
        if self.stage != "summarize" and self.brief is not None:
            raise ValueError("只有整理摘要时可以携带摘要")
        return self


class PreparationConfirm(InputDTO):
    expected_revision: int = Field(ge=1)
    brief: PreparationBrief


class PreparationRetry(InputDTO):
    expected_revision: int = Field(ge=1)


class PreparationInteraction(DTO):
    id: Id
    request_id: Id
    stage: Literal["chat", "summarize"]
    message: str
    status: Literal["pending", "succeeded", "failed"]
    reply: str | None
    error: Error | None


class PreparationSession(DTO):
    id: Id
    lesson_id: Id
    domain: PreparationDomain
    revision: int
    inputs: PreparationInputs
    draft: PreparationDraft = Field(default_factory=PreparationDraft)
    brief: PreparationBrief | None
    brief_revision: int
    confirmed_revision: int | None
    context_changed: bool
    interactions: list[PreparationInteraction]
