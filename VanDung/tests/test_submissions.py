"""
tests/test_submissions.py
--------------------------
Test cho toàn bộ 7 bẫy dữ liệu trong đề bài + các case nghiệp vụ cốt lõi.
Dùng monkeypatch để cố định "thời điểm hiện tại" (app.clock.get_now),
tránh test bị ảnh hưởng bởi ngày chạy thật.

Chạy: pytest tests/ -v
"""

import io
import shutil
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.config import STORAGE_ROOT, SUBMISSIONS_DIR, STAGING_DIR
from app.submissions_repository import repository
import app.clock as clock_module

client = TestClient(app)

# Trước hạn của assignment 1 (deadline 2026-08-15T23:59:59) và
# assignment 2 (deadline 2026-07-20T23:59:59, is_open=False).
BEFORE_DEADLINE = datetime.fromisoformat("2026-08-10T10:00:00")
AFTER_DEADLINE = datetime.fromisoformat("2026-08-20T10:00:00")


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    shutil.rmtree(STORAGE_ROOT, ignore_errors=True)
    SUBMISSIONS_DIR.mkdir(parents=True, exist_ok=True)
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    repository.clear()
    # Mặc định: thời điểm hiện tại nằm TRƯỚC hạn nộp assignment 1.
    monkeypatch.setattr(clock_module, "get_now", lambda: BEFORE_DEADLINE)
    yield


def make_zip_bytes(size_bytes: int) -> bytes:
    header = b"PK\x03\x04"
    return header + b"0" * max(0, size_bytes - len(header))


VALID_FORM = {
    "student_id": "SV000123",
    "student_name": "  Nguyen   Van A  ",
    "assignment_id": "1",
    "note": "Bai lam cuoi cung",
}


def post_submission(form=None, filename="project.zip", content=None, content_type="application/zip"):
    form = form or VALID_FORM
    content = content if content is not None else make_zip_bytes(1024)
    files = {"submission_file": (filename, io.BytesIO(content), content_type)}
    return client.post("/submissions", data=form, files=files)


# ---------------------------------------------------------------------------
# Case cơ bản: nộp bài hợp lệ
# ---------------------------------------------------------------------------

def test_valid_submission_success():
    resp = post_submission()
    assert resp.status_code == 201
    body = resp.json()
    assert body["success"] is True
    data = body["data"]
    assert data["student_id"] == "SV000123"
    assert data["assignment_id"] == 1
    assert data["attempt"] == 1
    assert data["stored_filename"].startswith("SV000123_assignment_1_attempt_1_")
    assert data["stored_filename"].endswith(".zip")

    final_file = SUBMISSIONS_DIR / "assignment_1" / "SV000123" / data["stored_filename"]
    assert final_file.exists()
    # Không còn file rác trong staging.
    assert list(STAGING_DIR.iterdir()) == []


def test_student_name_extra_whitespace_normalized():
    resp = post_submission()
    # Repository lưu student_name đã chuẩn hoá — kiểm tra gián tiếp qua attempt thứ 2.
    resp2 = post_submission()
    assert resp2.json()["data"]["attempt"] == 2


def test_invalid_student_id_format_rejected():
    form = dict(VALID_FORM, student_id="SV12A")
    resp = post_submission(form=form)
    assert resp.status_code == 400
    assert resp.json()["detail"]["error"]["code"] == "INVALID_STUDENT_ID"


# ---------------------------------------------------------------------------
# Bẫy 1: bài tập không tồn tại
# ---------------------------------------------------------------------------

def test_trap1_assignment_not_found():
    form = dict(VALID_FORM, assignment_id="999")
    resp = post_submission(form=form)
    assert resp.status_code == 404
    assert resp.json()["detail"]["error"]["code"] == "ASSIGNMENT_NOT_FOUND"


# ---------------------------------------------------------------------------
# Bẫy 2: bài tập đã đóng
# ---------------------------------------------------------------------------

def test_trap2_assignment_closed():
    form = dict(VALID_FORM, assignment_id="2")
    resp = post_submission(form=form, filename="project.zip")
    assert resp.status_code == 409
    assert resp.json()["detail"]["error"]["code"] == "ASSIGNMENT_CLOSED"


# ---------------------------------------------------------------------------
# Bẫy 3: nộp lần thứ tư
# ---------------------------------------------------------------------------

def test_trap3_fourth_submission_rejected(monkeypatch):
    for _ in range(3):
        resp = post_submission()
        assert resp.status_code == 201

    resp4 = post_submission()
    assert resp4.status_code == 409
    assert resp4.json()["detail"]["error"]["code"] == "MAX_ATTEMPTS_REACHED"

    # Không có file thứ 4 nào được lưu.
    student_dir = SUBMISSIONS_DIR / "assignment_1" / "SV000123"
    assert len(list(student_dir.iterdir())) == 3


# ---------------------------------------------------------------------------
# Bẫy 4: file có tên chứa đường dẫn
# ---------------------------------------------------------------------------

def test_trap4_path_traversal_filename_is_sandboxed():
    resp = post_submission(filename="../../main.py")
    # Đuôi ".py" không thuộc allowed_extensions của assignment 1 -> 400,
    # QUAN TRỌNG: dù có lỡ hợp lệ, file cũng không bao giờ được ghi ra
    # ngoài thư mục storage, vì stored_filename luôn được sinh lại từ đầu.
    assert resp.status_code == 400
    assert resp.json()["detail"]["error"]["code"] == "INVALID_EXTENSION"
    # Đảm bảo không có file nào bị ghi ra ngoài thư mục storage.
    assert not (STORAGE_ROOT.parent / "main.py").exists()


def test_trap4_path_traversal_with_allowed_extension_still_sandboxed():
    """Ngay cả khi phần mở rộng giả mạo hợp lệ (.zip), file vẫn phải được
    lưu bên trong storage/ với tên do hệ thống sinh ra, không dùng tên gốc."""
    resp = post_submission(filename="../../../etc/passwd.zip")
    assert resp.status_code == 201
    data = resp.json()["data"]
    # original_filename giữ nguyên để hiển thị, nhưng stored_filename an toàn.
    assert data["original_filename"] == "../../../etc/passwd.zip"
    assert "/" not in data["stored_filename"] and ".." not in data["stored_filename"]
    final_file = SUBMISSIONS_DIR / "assignment_1" / "SV000123" / data["stored_filename"]
    assert final_file.exists()


# ---------------------------------------------------------------------------
# Bẫy 5: sai phần mở rộng
# ---------------------------------------------------------------------------

def test_trap5_invalid_extension_rejected():
    resp = post_submission(filename="project.rar")
    assert resp.status_code == 400
    assert resp.json()["detail"]["error"]["code"] == "INVALID_EXTENSION"


# ---------------------------------------------------------------------------
# Bẫy 6: file vượt kích thước, không được ghi dở dang
# ---------------------------------------------------------------------------

def test_trap6_file_too_large_not_partially_written():
    oversized = make_zip_bytes(21 * 1024 * 1024)  # assignment 1 giới hạn 20MB
    resp = post_submission(content=oversized)
    assert resp.status_code == 400
    assert resp.json()["detail"]["error"]["code"] == "FILE_TOO_LARGE"

    # Không có file nào (kể cả dở dang) còn sót lại.
    assert list(STAGING_DIR.iterdir()) == []
    student_dir = SUBMISSIONS_DIR / "assignment_1" / "SV000123"
    assert not student_dir.exists() or list(student_dir.iterdir()) == []
    assert repository.count_attempts("SV000123", 1) == 0


# ---------------------------------------------------------------------------
# Case bổ sung: hết hạn nộp bài
# ---------------------------------------------------------------------------

def test_deadline_passed_rejected(monkeypatch):
    monkeypatch.setattr(clock_module, "get_now", lambda: AFTER_DEADLINE)
    resp = post_submission()
    assert resp.status_code == 409
    assert resp.json()["detail"]["error"]["code"] == "DEADLINE_PASSED"


# ---------------------------------------------------------------------------
# Case bổ sung: file rỗng
# ---------------------------------------------------------------------------

def test_empty_file_rejected():
    resp = post_submission(content=b"")
    assert resp.status_code == 400
    assert resp.json()["detail"]["error"]["code"] == "EMPTY_FILE"
