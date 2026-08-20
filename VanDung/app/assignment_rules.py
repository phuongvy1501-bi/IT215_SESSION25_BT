"""
assignment_rules.py
--------------------
Các hàm kiểm tra thuần liên quan tới bài tập: tồn tại, đang mở, còn hạn.
Nhận "now" như một tham số thay vì tự gọi datetime.now() bên trong,
để dễ test với các mốc thời gian giả lập.
"""

from datetime import datetime

from app.data import Assignment, get_assignment
from app.exceptions import (
    AssignmentNotFoundError,
    AssignmentClosedError,
    DeadlinePassedError,
)


def get_assignment_or_raise(assignment_id: int) -> Assignment:
    assignment = get_assignment(assignment_id)
    if assignment is None:
        raise AssignmentNotFoundError(assignment_id)
    return assignment


def check_assignment_open(assignment: Assignment) -> None:
    if not assignment["is_open"]:
        raise AssignmentClosedError()


def check_deadline(assignment: Assignment, now: datetime) -> None:
    if now > assignment["deadline"]:
        raise DeadlinePassedError()
