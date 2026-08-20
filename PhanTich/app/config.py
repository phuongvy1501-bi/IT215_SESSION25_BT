"""
config.py
---------
Toàn bộ hằng số cấu hình: đường dẫn thư mục, giới hạn kích thước,
định dạng file hợp lệ, chunk size khi đọc/ghi file.
Tách riêng để dễ chỉnh sửa mà không đụng vào logic nghiệp vụ.
"""

from pathlib import Path

# --- Thư mục lưu trữ ---
BASE_STORAGE_DIR = Path("storage")
STAGING_DIR = BASE_STORAGE_DIR / "staging"          # nơi lưu tạm khi đang xử lý
FINAL_DIR = BASE_STORAGE_DIR / "applications"        # nơi lưu chính thức khi đã pass hết kiểm tra

# --- Kích thước ---
CHUNK_SIZE = 1024 * 1024              # đọc/ghi 1MB mỗi lần
CV_MAX_SIZE = 10 * 1024 * 1024        # 10MB
AVATAR_MAX_SIZE = 3 * 1024 * 1024     # 3MB

# --- Định dạng cho phép ---
CV_ALLOWED_EXT = {".pdf", ".docx"}
AVATAR_ALLOWED_EXT = {".jpg", ".jpeg", ".png"}

# --- Chữ ký nhị phân (magic number) để xác thực nội dung thật của file ---
CV_MAGIC_NUMBERS = {
    ".pdf": [b"%PDF-"],
    ".docx": [b"PK\x03\x04"],   # .docx thực chất là file zip (Office Open XML)
}

AVATAR_MAGIC_NUMBERS = {
    ".jpg": [b"\xff\xd8\xff"],
    ".jpeg": [b"\xff\xd8\xff"],
    ".png": [b"\x89PNG\r\n\x1a\n"],
}


def ensure_directories() -> None:
    """Đảm bảo các thư mục lưu trữ tồn tại trước khi chạy app."""
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
