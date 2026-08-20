"""
file_validators.py
-------------------
Kiểm tra các quy tắc nghiệp vụ về file dựa trên cấu hình của TỪNG bài tập
(allowed_extensions, max_size_mb) — khác với file_naming.py (chỉ lo việc
đặt tên an toàn).
"""

from app.data import Assignment
from app.file_naming import extract_safe_extension
from app.exceptions import EmptyFilenameError, InvalidExtensionError


def validate_filename_present(filename: str | None) -> None:
    if not filename or not filename.strip():
        raise EmptyFilenameError()


def validate_extension(original_filename: str, assignment: Assignment) -> str:
    """Trả về extension hợp lệ (đã lowercase), raise lỗi nếu không thuộc danh sách cho phép."""
    ext = extract_safe_extension(original_filename)
    allowed = [e.lower() for e in assignment["allowed_extensions"]]
    if ext not in allowed:
        raise InvalidExtensionError(ext or "(không có đuôi)", assignment["allowed_extensions"])
    return ext


def max_size_bytes(assignment: Assignment) -> int:
    return assignment["max_size_mb"] * 1024 * 1024
