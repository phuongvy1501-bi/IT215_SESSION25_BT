"""
data.py
-------
Dữ liệu bài tập mẫu, mô phỏng một bảng `assignments` trong DB.
Khi triển khai thực tế, thay bằng truy vấn ORM tới bảng thật.
"""

from datetime import datetime
from typing import Optional, TypedDict


class Assignment(TypedDict):
    id: int
    title: str
    deadline: datetime
    allowed_extensions: list[str]
    max_size_mb: int
    is_open: bool


assignments: dict[int, Assignment] = {
    1: {
        "id": 1,
        "title": "FastAPI CRUD",
        "deadline": datetime.fromisoformat("2026-08-15T23:59:59"),
        "allowed_extensions": [".zip", ".pdf"],
        "max_size_mb": 20,
        "is_open": True,
    },
    2: {
        "id": 2,
        "title": "Python Final Project",
        "deadline": datetime.fromisoformat("2026-07-20T23:59:59"),
        "allowed_extensions": [".zip"],
        "max_size_mb": 50,
        "is_open": False,
    },
}


def get_assignment(assignment_id: int) -> Optional[Assignment]:
    return assignments.get(assignment_id)
