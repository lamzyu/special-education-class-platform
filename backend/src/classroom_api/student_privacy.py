"""Redact structured student sensitive fields at the agent boundary."""
from classroom_contracts.models import SensitiveInfo


def redact_student(student):
    return student.model_copy(update={"sensitive": SensitiveInfo()})


def redact_lesson(lesson):
    return lesson.model_copy(update={"student_snapshots": [redact_student(s) for s in lesson.student_snapshots]})


def redact_request(request):
    updates = {}
    if hasattr(request, "students"):
        updates["students"] = [redact_student(s) for s in request.students]
    if hasattr(request, "lesson"):
        updates["lesson"] = redact_lesson(request.lesson)
    if hasattr(request, "plan_snapshots"):
        updates["plan_snapshots"] = [snapshot.model_copy(update={"student_snapshots": [redact_student(s) for s in snapshot.student_snapshots]}) for snapshot in request.plan_snapshots]
    return request.model_copy(update=updates)
