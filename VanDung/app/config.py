"""
config.py
---------
Hằng số cấu hình dùng chung trong toàn bộ ứng dụng.
"""

from pathlib import Path

STORAGE_ROOT = Path("storage")
SUBMISSIONS_DIR = STORAGE_ROOT / "submissions"
STAGING_DIR = STORAGE_ROOT / "staging"

CHUNK_SIZE = 1024 * 1024  # đọc/ghi 1MB mỗi lần
MAX_ATTEMPTS = 3


def ensure_directories() -> None:
    SUBMISSIONS_DIR.mkdir(parents=True, exist_ok=True)
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
