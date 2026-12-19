import logging

from classroom_contracts.agent import AgentRequest, AgentResponse, PlanResult, PrepareRequest
from classroom_contracts.models import Error
from classroom_contracts.preparation import PreparationAgentRequest, PreparationInputs

from .providers import student_materials
from .providers.agentarts import AgentArtsProvider
from .providers.base import Provider
from .providers.mock import MockProvider
from .settings import Settings
from .tools.questions import validate_questions
from .tools.statistics import summarize

log = logging.getLogger(__name__)


class AgentService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.provider: Provider = (
            MockProvider(settings) if settings.agent_provider == "mock" else AgentArtsProvider(settings)
        )
        self.is_mock = settings.agent_provider == "mock"

    async def prepare(self, request: PrepareRequest) -> AgentResponse:
        return await self.run(request)

    async def run(self, request: AgentRequest) -> AgentResponse:
        log.info("agent operation=%s request_id=%s", request.operation, request.request_id)
        if request.operation == "student_materials":
            return await student_materials.run(request, self.settings)
        if request.operation == "prepare" and request.params.preparation_ref:
            from .providers.preparation import run

            if request.params.domain is None or request.params.confirmed_brief is None:
                return AgentResponse(contract_version="1.0", request_id=request.request_id,
                                     status="failed", questions=[], result=None,
                                     error=Error(code="PREPARATION_INVALID", message="缺少确认摘要", fields=[]))
            response = await run(PreparationAgentRequest(
                request_id=request.request_id, domain=request.params.domain, stage="generate",
                lesson=request.lesson, students=request.students,
                previous_reports=request.previous_reports,
                inputs=request.params.preparation_inputs or PreparationInputs(description=request.params.teacher_request),
                brief=request.params.confirmed_brief,
                teaching_references=request.params.teaching_references,
            ), self.settings)
            return AgentResponse(
                contract_version="1.0", request_id=request.request_id, status=response.status,
                questions=[], result=PlanResult(kind="plan", data=response.plan) if response.plan else None,
                error=response.error,
            )
        if self.is_mock and request.operation != "prepare":
            return AgentResponse(
                contract_version="1.0",
                request_id=request.request_id,
                status="failed",
                questions=[],
                result=None,
                error=Error(
                    code="REAL_AGENT_REQUIRED",
                    message="教学内容同步、课堂调整与智能报告需要配置真实Agent服务",
                    fields=[],
                ),
            )
        response = await self.provider.generate(request)
        if response.status == "needs_input" and request.operation == "report":
            return AgentResponse(
                contract_version="1.0", request_id=request.request_id, status="failed",
                questions=[], result=None,
                error=Error(code="REPORT_WORKFLOW_OUTDATED", message="报告服务版本需要更新，请联系管理员", fields=[]),
            )
        if response.status == "needs_input":
            try:
                validate_questions(request, response)
            except ValueError:
                return AgentResponse(
                    contract_version="1.0",
                    request_id=request.request_id,
                    status="failed",
                    questions=[],
                    result=None,
                    error=Error(
                        code="AGENT_QUESTION_INVALID",
                        message="补问与当前课堂资料不匹配，请重新生成",
                        fields=[],
                    ),
                )
        if response.status == "succeeded" and response.result.kind == "report":
            response.result.data.statistics = summarize(request.records)
        return response
