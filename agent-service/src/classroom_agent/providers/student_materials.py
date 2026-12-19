"""Call the independent student materials workflow."""

import json

import httpx
from classroom_contracts.agent import AgentResponse, StudentMaterialsRequest, StudentMaterialsResult
from classroom_contracts.models import Error
from classroom_contracts.student_materials import StudentMaterialsOutput

from ..settings import Settings
from .classroom_payload import classroom_payload
from .workflow_output import workflow_answer


def decode(payload: object) -> StudentMaterialsOutput:
    if isinstance(payload, str):
        payload = json.loads(payload)
    if not isinstance(payload, dict):
        raise ValueError("材料服务没有返回对象")
    if "protocol_version" in payload:
        payload = classroom_payload(payload)
        if payload.get("status") == "succeeded" and not payload.get("resources"):
            payload = {**payload, "status": "needs_input", "resources": [], "message": "当前没有可用的学生材料"}
        return StudentMaterialsOutput.model_validate(payload)
    for key in ("responseContent", "response_content", "outputs", "output", "data", "result", "answer", "content"):
        if key in payload:
            return decode(payload[key])
    raise ValueError("材料服务缺少最终输出")


def failure(request_id: str, code: str, message: str) -> AgentResponse:
    return AgentResponse(
        contract_version="1.0", request_id=request_id, status="failed",
        questions=[], result=None, error=Error(code=code, message=message, fields=[]),
    )


async def run(request: StudentMaterialsRequest, settings: Settings) -> AgentResponse:
    if not settings.student_materials_configured:
        return failure(request.request_id, "STUDENT_MATERIALS_NOT_CONFIGURED", "学生材料服务尚未配置")
    try:
        async with httpx.AsyncClient(timeout=settings.agentarts_timeout_sec) as client:
            response = await client.post(
                settings.student_materials_url,
                headers={
                    "Authorization": f"Bearer {settings.student_materials_key}",
                    "X-Request-Id": request.request_id,
                    "X-Invoke-Mode": "published",
                    "x-hw-agentarts-session-id": request.request_id,
                },
                json={"query": json.dumps(classroom_payload(request.model_dump(mode="json", exclude={"contract_version", "operation"})), ensure_ascii=False)},
            )
            response.raise_for_status()
        if "text/event-stream" in response.headers.get("content-type", ""):
            output = decode(workflow_answer(response.text))
        else:
            output = decode(response.json())
        if (output.request_id, output.plan_version) != (request.request_id, request.plan_version):
            raise ValueError("学生材料响应与请求不匹配")
    except httpx.TimeoutException:
        return failure(request.request_id, "STUDENT_MATERIALS_TIMEOUT", "学生材料生成超时，请重试")
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in (401, 403):
            return failure(request.request_id, "STUDENT_MATERIALS_AUTH_FAILED", "学生材料服务鉴权失败，请检查配置")
        return failure(request.request_id, "STUDENT_MATERIALS_UNAVAILABLE", "学生材料服务调用失败，请重试")
    except httpx.HTTPError:
        return failure(request.request_id, "STUDENT_MATERIALS_UNAVAILABLE", "学生材料服务暂不可用，请重试")
    except (ValueError, TypeError, KeyError):
        return failure(request.request_id, "STUDENT_MATERIALS_OUTPUT_INVALID", "学生材料服务返回内容不符合约定")
    if output.status == "needs_input":
        return failure(
            request.request_id, "STUDENT_MATERIALS_NEEDS_INPUT", output.message or "请补充教案后重新生成",
        )
    order = {"visual_schedule": 0, "steps": 1, "checklist": 2}
    resources = sorted(output.resources, key=lambda item: order[item.section])
    return AgentResponse(
        contract_version="1.0", request_id=request.request_id, status="succeeded", questions=[],
        result=StudentMaterialsResult(kind="student_materials", data=resources), error=None,
    )
