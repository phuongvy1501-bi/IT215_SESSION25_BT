"""
tests/test_applications.py
---------------------------
Tối thiểu 3 test case theo yêu cầu đề bài (+1 case bổ sung: trùng hồ sơ).
Chạy bằng: pytest tests/ -v

Dùng FastAPI TestClient — mỗi test dùng io.BytesIO để giả lập file upload,
không cần file thật trên đĩa.
"""

import io
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.config import STAGING_DIR, FINAL_DIR
from app.db import repository

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_storage():
    """Dọn sạch storage và DB giả trước mỗi test để các test độc lập nhau."""
    shutil.rmtree(STAGING_DIR, ignore_errors=True)
    shutil.rmtree(FINAL_DIR, ignore_errors=True)
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    repository._records.clear()
    repository._unique_index.clear()
    yield


def make_pdf_bytes(size_bytes: int) -> bytes:
    """Tạo nội dung giả có magic number PDF hợp lệ, đủ dung lượng chỉ định."""
    header = b"%PDF-1.4\n"
    padding = b"0" * max(0, size_bytes - len(header))
    return header + padding


def make_png_bytes(size_bytes: int) -> bytes:
    header = b"\x89PNG\r\n\x1a\n"
    padding = b"0" * max(0, size_bytes - len(header))
    return header + padding


def make_exe_bytes_disguised_as_png(size_bytes: int) -> bytes:
    """Nội dung thực chất không phải PNG (giả mạo phần mở rộng)."""
    header = b"MZ\x90\x00"  # magic number thật của file .exe
    padding = b"0" * max(0, size_bytes - len(header))
    return header + padding


FORM_DATA = {
    "full_name": "Nguyen Van A",
    "email": "vana@example.com",
    "phone": "0912345678",
    "position": "Backend Developer",
}


def test_case1_valid_application_success():
    """Case 1: hồ sơ hợp lệ hoàn toàn -> 201, file nằm trong thư mục chính thức."""
    files = {
        "cv_file": ("resume.pdf", io.BytesIO(make_pdf_bytes(5 * 1024 * 1024)), "application/pdf"),
        "avatar_file": ("avatar.png", io.BytesIO(make_png_bytes(1 * 1024 * 1024)), "image/png"),
    }
    resp = client.post("/applications", data=FORM_DATA, files=files)

    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "success"
    app_id = body["application_id"]

    final_dir = FINAL_DIR / app_id
    assert (final_dir / "cv.pdf").exists()
    assert (final_dir / "avatar.png").exists()
    # Staging phải được dọn sạch, không còn file rác.
    assert not (STAGING_DIR / app_id).exists()


def test_case2_avatar_content_spoofed_rolls_back_cv():
    """Case 2: CV hợp lệ, nhưng ảnh có đuôi .png song nội dung thật là .exe.
    Kỳ vọng: 415, CV KHÔNG được lưu (rollback toàn bộ), không rác trong staging."""
    files = {
        "cv_file": ("resume.pdf", io.BytesIO(make_pdf_bytes(4 * 1024 * 1024)), "application/pdf"),
        "avatar_file": (
            "avatar.png",
            io.BytesIO(make_exe_bytes_disguised_as_png(500 * 1024)),
            "image/png",
        ),
    }
    resp = client.post("/applications", data=FORM_DATA, files=files)

    assert resp.status_code == 415
    assert resp.json()["detail"]["code"] == "INVALID_AVATAR_CONTENT"

    # Không có hồ sơ nào được ghi nhận.
    assert len(repository._records) == 0
    # Thư mục applications không chứa file rác nào từ request này.
    assert list(FINAL_DIR.iterdir()) == []
    assert list(STAGING_DIR.iterdir()) == []


def test_case3_cv_too_large_stops_early():
    """Case 3: CV vượt quá 10MB -> 413, không lưu file nào, không rác."""
    files = {
        "cv_file": ("resume.pdf", io.BytesIO(make_pdf_bytes(12 * 1024 * 1024)), "application/pdf"),
        "avatar_file": ("avatar.png", io.BytesIO(make_png_bytes(2 * 1024 * 1024)), "image/png"),
    }
    resp = client.post("/applications", data=FORM_DATA, files=files)

    assert resp.status_code == 413
    assert resp.json()["detail"]["code"] == "CV_TOO_LARGE"
    assert len(repository._records) == 0
    assert list(FINAL_DIR.iterdir()) == []
    assert list(STAGING_DIR.iterdir()) == []


def test_case4_duplicate_application_rejected_without_touching_files():
    """Case bổ sung: nộp trùng email + position -> 409 ngay từ đầu,
    không tốn công lưu file nào cả."""
    files1 = {
        "cv_file": ("resume.pdf", io.BytesIO(make_pdf_bytes(1 * 1024 * 1024)), "application/pdf"),
        "avatar_file": ("avatar.png", io.BytesIO(make_png_bytes(500 * 1024)), "image/png"),
    }
    first = client.post("/applications", data=FORM_DATA, files=files1)
    assert first.status_code == 201

    files2 = {
        "cv_file": ("resume2.pdf", io.BytesIO(make_pdf_bytes(1 * 1024 * 1024)), "application/pdf"),
        "avatar_file": ("avatar2.png", io.BytesIO(make_png_bytes(500 * 1024)), "image/png"),
    }
    second = client.post("/applications", data=FORM_DATA, files=files2)

    assert second.status_code == 409
    assert second.json()["detail"]["code"] == "DUPLICATE_APPLICATION"
    # Chỉ có 1 hồ sơ được ghi nhận.
    assert len(repository._records) == 1
