"""Domain preparation transport, separate from the existing classroom controller."""

import json
from difflib import SequenceMatcher

import httpx
from classroom_contracts.agent import PrepareParams, PrepareRequest
from classroom_contracts.models import Error, KnowledgeRef
from classroom_contracts.preparation import (
    PreparationAgentRequest,
    PreparationAgentResponse,
    PreparationBrief,
)
from json_repair import repair_json
from pydantic import ValidationError

from ..settings import Settings
from .classroom_payload import classroom_payload
from .mock import build_plan
from .workflow_output import workflow_answer


def failed(
    request: PreparationAgentRequest, code: str, message: str, *, fields: list[str] | None = None,
) -> PreparationAgentResponse:
    return PreparationAgentResponse(
        protocol_version="preparation.v1", request_id=request.request_id,
        domain=request.domain, stage=request.stage, status="failed",
        error=Error(code=code, message=message, fields=fields or []),
    )


def clean_plan_references(plan: dict, references) -> dict:
    """Keep valid references without letting bad citation metadata block a plan."""
    plan = dict(plan)
    supplied = {item.source.knowledge_id: item.source for item in references}
    valid = {}
    raw_references = plan.get("references")
    for item in raw_references if isinstance(raw_references, list) else []:
        if not isinstance(item, dict):
            continue
        source_id = item.get("knowledge_id")
        if not isinstance(source_id, str):
            continue
        if source_id.startswith("graph-"):
            if source_id in supplied:
                valid[source_id] = supplied[source_id]
        else:
            try:
                valid[source_id] = KnowledgeRef.model_validate(item)
            except (ValidationError, ValueError, TypeError):
                continue
    # A workflow may return only the source id on a task.
    activities = plan.get("activities")
    if isinstance(activities, list):
        for activity in activities:
            if not isinstance(activity, dict):
                continue
            for task in activity.get("tasks", []) if isinstance(activity.get("tasks"), list) else []:
                if not isinstance(task, dict):
                    continue
                ids = task.get("knowledge_refs")
                if not isinstance(ids, list):
                    task["knowledge_refs"] = []
                    continue
                for source_id in ids:
                    if isinstance(source_id, str) and source_id in supplied:
                        valid[source_id] = supplied[source_id]
                task["knowledge_refs"] = [source_id for source_id in ids
                                          if isinstance(source_id, str) and source_id in valid]
    plan["references"] = [item.model_dump(mode="json") for item in valid.values()]
    return plan


def decode(payload: object, references=()) -> PreparationAgentResponse:
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError:
            original = payload
            repaired = repair_json(original, ensure_ascii=False)
            matcher = SequenceMatcher(a=original, b=repaired, autojunk=False)
            for operation, start, end, new_start, new_end in matcher.get_opcodes():
                if operation != "equal" and any(char.isalnum() for char in original[start:end] + repaired[new_start:new_end]):
                    raise ValueError("JSON 修复涉及业务内容")
            payload = json.loads(repaired)
    if not isinstance(payload, dict):
        raise ValueError("备课服务没有返回对象")
    if "protocol_version" in payload and "request_id" in payload:
        if payload.get("stage") == "generate" and isinstance(payload.get("plan"), dict):
            payload = {**payload, "plan": clean_plan_references(payload["plan"], references)}
        return PreparationAgentResponse.model_validate(classroom_payload(payload))
    for key in ("outputs", "output", "data", "result", "responseContent", "response_content", "answer", "content"):
        if key in payload:
            try:
                return decode(payload[key], references)
            except (ValueError, TypeError):
                continue
    raise ValueError("备课服务返回内容不符合协议")


def decode_stream(text: str, references=()) -> PreparationAgentResponse:
    return decode(workflow_answer(text), references)


async def run(request: PreparationAgentRequest, settings: Settings) -> PreparationAgentResponse:
    if request.domain == "aac":
        return failed(request, "PREPARATION_NOT_CONFIGURED", "当前领域尚未配置智能服务")
    if settings.preparation_provider == "mock":
        result = dict(protocol_version="preparation.v1", request_id=request.request_id,
                      domain=request.domain, stage=request.stage, status="succeeded")
        if request.stage == "chat":
            return PreparationAgentResponse(**result, message="这是模拟回复。请补充本课目标或学生已有能力。")
        if request.stage == "summarize":
            descriptions = [request.inputs.goals, request.inputs.description] + [
                message.text for message in request.messages if message.role == "teacher"
            ]
            suggestions = {}
            if request.brief is not None:
                suggestions = {
                    "student_context": "请根据学生档案核对当前能力与沟通方式。",
                    "task_breakdown": "模拟示例：示范、练习，再检查完成情况。",
                    "activity": "模拟示例：围绕课堂主题安排实践活动。",
                    "supports": "模拟示例：按需要提示，并逐步减少提示。",
                    "observation": "模拟示例：记录独立完成和提示后完成的情况。",
                }
            return PreparationAgentResponse(**result, brief=PreparationBrief(
                title=request.lesson.title, goals="\n".join(filter(None, descriptions)),
                unknowns="请教师核对并补充课堂目标、学生能力和支持方式。",
                **suggestions,
            ))
        if any(not student.communication_modes for student in request.students):
            return failed(request, "MOCK_CONTEXT_INSUFFICIENT", "请先补齐学生沟通方式")
        legacy = PrepareRequest(
            contract_version="1.0", request_id=request.request_id, operation="prepare",
            lesson=request.lesson, students=request.students, records=[], plan_snapshots=[],
            adjustments=[], previous_reports=[], answers=[], params=PrepareParams(teacher_request=""),
        )
        plan = build_plan(legacy)
        plan.goals = request.brief.goals if request.brief else ""
        plan.title = f"模拟示例：{plan.title}"
        plan.resources = []
        return PreparationAgentResponse(**result, plan=plan)

    if not settings.preparation_configured(request.domain):
        return failed(request, "PREPARATION_NOT_CONFIGURED", "当前领域尚未配置智能服务")
    url, key = settings.preparation_target(request.domain)
    try:
        payload = request.model_dump(mode="json")
        if request.stage != "generate":
            payload.pop("teaching_references", None)
        async with httpx.AsyncClient(timeout=settings.agentarts_timeout_sec) as client:
            response = await client.post(
                url, headers={"Authorization": f"Bearer {key}", "X-Request-Id": request.request_id,
                              "X-Invoke-Mode": "published", "x-hw-agentarts-session-id": request.request_id},
                json={"query": json.dumps(classroom_payload(payload), ensure_ascii=False)},
            )
            response.raise_for_status()
            result = decode_stream(response.text, request.teaching_references) if "text/event-stream" in response.headers.get(
                "content-type", ""
            ) else decode(response.json(), request.teaching_references)
        if (result.request_id, result.domain, result.stage) != (request.request_id, request.domain, request.stage):
            raise ValueError("备课响应与请求不匹配")
        if (
            request.domain in {"academic", "life_community", "communication", "reasoning", "arts"}
            and request.stage == "generate"
            and result.plan is not None
        ):
            for index, resource in enumerate(result.plan.resources):
                if resource.audience != "teacher":
                    return failed(
                        request, "PREPARATION_OUTPUT_INVALID",
                        f"备课服务返回的第 {index + 1} 项资源必须标明教师受众，请重试。",
                        fields=[f"plan.resources[{index}].audience"],
                    )
        return result
    except httpx.TimeoutException:
        return failed(request, "PREPARATION_TIMEOUT", "备课服务响应超时，请重试")
    except httpx.HTTPError:
        return failed(request, "PREPARATION_UNAVAILABLE", "备课服务调用失败，请检查配置和网络")
    except (ValidationError, ValueError, TypeError, KeyError):
        return failed(request, "PREPARATION_OUTPUT_INVALID", "备课服务返回内容不符合约定")
