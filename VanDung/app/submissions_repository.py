"""
submissions_repository.py
--------------------------
Kho lưu trữ các lần nộp bài, mô phỏng bảng `submissions` trong DB.
Chỉ ghi nhận (insert) sau khi file đã lưu thành công — service.py
đảm bảo thứ tự gọi đúng.
"""

from dataclasses import dataclass
from datetime import datetime

from app.exceptions import MaxAttemptsReachedError
from app.config import MAX_ATTEMPTS


@dataclass
class SubmissionRecord:
    student_id: str
    student_name: str
    assignment_id: int
    attempt: int
    note: str | None
    original_filename: str
    stored_filename: str
    stored_path: str
    file_size: int
    submitted_at: datetime


class InMemorySubmissionsRepository:
    def __init__(self):
        self._records: list[SubmissionRecord] = []

    def count_attempts(self, student_id: str, assignment_id: int) -> int:
        return sum(
            1
            for r in self._records
            if r.student_id == student_id and r.assignment_id == assignment_id
        )

    def check_can_submit(self, student_id: str, assignment_id: int) -> int:
        """Trả về số thứ tự attempt tiếp theo nếu còn được phép nộp,
        ngược lại raise MaxAttemptsReachedError."""
        current_count = self.count_attempts(student_id, assignment_id)
        if current_count >= MAX_ATTEMPTS:
            raise MaxAttemptsReachedError(MAX_ATTEMPTS)
        return current_count + 1

    def add(self, record: SubmissionRecord) -> None:
        self._records.append(record)

    def clear(self) -> None:
        self._records.clear()


repository = InMemorySubmissionsRepository()
