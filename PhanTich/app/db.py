"""
db.py
-----
Lớp truy cập dữ liệu (data access layer) — mô phỏng bằng dict trong bộ nhớ
để demo được độc lập, không cần cài database thật.

Khi triển khai thực tế: thay thế bằng SQLAlchemy/ORM, với:
- Unique constraint (email, position) ở cấp DB để tránh race condition
  khi hai request trùng nhau đến gần như đồng thời.
"""

from dataclasses import dataclass, field
from typing import Dict, Tuple

from app.exceptions import DuplicateApplicationError


@dataclass
class ApplicationRecord:
    application_id: str
    full_name: str
    email: str
    phone: str
    position: str
    cv_path: str
    avatar_path: str


class InMemoryApplicationRepository:
    """Giả lập bảng `applications` với unique key (email, position)."""

    def __init__(self):
        self._records: Dict[str, ApplicationRecord] = {}
        self._unique_index: set[Tuple[str, str]] = set()

    def exists(self, email: str, position: str) -> bool:
        return (email.lower(), position.lower()) in self._unique_index

    def check_not_duplicate(self, email: str, position: str) -> None:
        if self.exists(email, position):
            raise DuplicateApplicationError()

    def insert(self, record: ApplicationRecord) -> None:
        key = (record.email.lower(), record.position.lower())
        if key in self._unique_index:
            # Bảo vệ thêm lần cuối trước khi ghi (chống race condition cơ bản).
            raise DuplicateApplicationError()
        self._records[record.application_id] = record
        self._unique_index.add(key)

    def get(self, application_id: str) -> ApplicationRecord | None:
        return self._records.get(application_id)


# Instance dùng chung toàn app (đơn giản hoá cho demo; thực tế nên dùng
# dependency injection qua FastAPI Depends + session DB thật).
repository = InMemoryApplicationRepository()
