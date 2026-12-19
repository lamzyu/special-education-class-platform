"""Read the final answer from an AgentArts workflow event stream."""

import json


def workflow_answer(text: str) -> object:
    answer = None
    finished = False
    for block in text.replace("\r\n", "\n").split("\n\n"):
        data = "\n".join(line[5:].lstrip() for line in block.splitlines() if line.startswith("data:"))
        if not data:
            continue
        event = json.loads(data)
        if not isinstance(event, dict):
            raise ValueError("备课工作流事件格式无效")
        if event.get("event") == "error":
            raise ValueError("备课工作流运行失败")
        if event.get("event") == "workflow_end":
            answer = event["data"]["answer"]
        if event.get("event") == "workflow_finished":
            details = event["data"]
            if not isinstance(details, dict):
                raise ValueError("备课工作流结果格式无效")
            status = details.get("status")
            if isinstance(status, dict) and status.get("desc") not in (None, "succeeded"):
                raise ValueError("备课工作流运行失败")
            answer = details["outputs"]["responseContent"]
        if event.get("event") == "end":
            finished = True
    if not finished or answer is None:
        raise ValueError("备课工作流没有完整结束")
    return answer
