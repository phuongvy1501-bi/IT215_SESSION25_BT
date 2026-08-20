"""
validators.py
--------------
Kiểm tra thuần dữ liệu sinh viên (không đụng file, không đụng DB).
Tách riêng để unit test độc lập, không cần dựng FastAPI app.
"""

import re

from app.exceptions import InvalidStudentIdError, InvalidStudentNameError

STUDENT_ID_PATTERN = re.compile(r"^SV\d{6}$")


def validate_student_id(student_id: str) -> str:
    student_id = (student_id or "").strip()
    if not student_id or not STUDENT_ID_PATTERN.match(student_id):
        raise InvalidStudentIdError()
    return student_id


def normalize_student_name(student_name: str) -> str:
    """Loại bỏ khoảng trắng thừa: trim hai đầu + gộp nhiều khoảng trắng liên tiếp thành một."""
    if not student_name or not student_name.strip():
        raise InvalidStudentNameError()
    return re.sub(r"\s+", " ", student_name.strip())
