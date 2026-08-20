"""
validators.py
-------------
Các hàm kiểm tra thuần (pure functions), không đụng tới I/O mạng hay DB:
- Kiểm tra phần mở rộng file
- Kiểm tra magic number (chữ ký nhị phân thật của file)

Tách riêng khỏi storage.py để dễ unit test độc lập, không cần mock file thật.
"""

from pathlib import Path

from app.config import (
    CV_ALLOWED_EXT,
    AVATAR_ALLOWED_EXT,
    CV_MAGIC_NUMBERS,
    AVATAR_MAGIC_NUMBERS,
)
from app.exceptions import InvalidFileTypeError, InvalidFileContentError


def get_extension(filename: str) -> str:
    return Path(filename).suffix.lower()


def validate_cv_extension(filename: str) -> str:
    ext = get_extension(filename)
    if ext not in CV_ALLOWED_EXT:
        raise InvalidFileTypeError("cv")
    return ext


def validate_avatar_extension(filename: str) -> str:
    ext = get_extension(filename)
    if ext not in AVATAR_ALLOWED_EXT:
        raise InvalidFileTypeError("avatar")
    return ext


def _check_magic_number(header: bytes, ext: str, magic_map: dict) -> bool:
    signatures = magic_map.get(ext, [])
    return any(header.startswith(sig) for sig in signatures)


def validate_cv_content(file_path: Path, ext: str) -> None:
    """Đọc vài byte đầu để xác thực nội dung thật, tránh trường hợp
    malware.exe bị đổi tên thành resume.pdf."""
    with open(file_path, "rb") as f:
        header = f.read(16)
    if not _check_magic_number(header, ext, CV_MAGIC_NUMBERS):
        raise InvalidFileContentError("cv")


def validate_avatar_content(file_path: Path, ext: str) -> None:
    with open(file_path, "rb") as f:
        header = f.read(16)
    if not _check_magic_number(header, ext, AVATAR_MAGIC_NUMBERS):
        raise InvalidFileContentError("avatar")
