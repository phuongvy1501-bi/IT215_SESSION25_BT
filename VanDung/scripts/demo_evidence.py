"""
scripts/demo_evidence.py
-------------------------
Chạy qua toàn bộ case nghiệp vụ chính + 7 bẫy dữ liệu bằng TestClient thật
(gọi thẳng vào ứng dụng FastAPI, không mock service), in kết quả ra màn hình
để làm bằng chứng kiểm thử dạng văn bản.

Lưu ý: assignment 1 có deadline 2026-08-15, đã trôi qua so với ngày hệ thống
thật (2026-08-19+), nên script "đóng băng" đồng hồ hệ thống (app.clock.get_now)
về một mốc thời gian trước hạn để có thể demo case thành công. Đây là kỹ
thuật test hợp lệ, giống hệt cách tests/test_submissions.py làm.

Chạy: python scripts/demo_evidence.py
"""

import io
import shutil
from datetime import datetime
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.config import STORAGE_ROOT, SUBMISSIONS_DIR, STAGING_DIR
from app.submissions_repository import repository

client = TestClient(app)
BEFORE_DEADLINE = datetime.fromisoformat("2026-08-10T10:00:00")
AFTER_DEADLINE = datetime.fromisoformat("2026-08-20T10:00:00")


def reset_state():
    shutil.rmtree(STORAGE_ROOT, ignore_errors=True)
    SUBMISSIONS_DIR.mkdir(parents=True, exist_ok=True)
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    repository.clear()


def make_zip(size=1024):
    return b"PK\x03\x04" + b"0" * max(0, size - 4)


def show(title, resp):
    print(f"\n--- {title} ---")
    print(f"HTTP {resp.status_code}")
    print(resp.json())


def submit(form, filename="project.zip", content=None, ctype="application/zip"):
    content = content if content is not None else make_zip()
    files = {"submission_file": (filename, io.BytesIO(content), ctype)}
    return client.post("/submissions", data=form, files=files)


BASE_FORM = {
    "student_id": "SV000123",
    "student_name": "  Nguyen   Van A  ",
    "assignment_id": "1",
    "note": "Bai lam demo",
}

reset_state()
with patch("app.clock.get_now", return_value=BEFORE_DEADLINE):
    show("Case thanh cong: nop bai hop le (attempt 1)", submit(BASE_FORM))
    show("Case thanh cong: nop lai lan 2 (attempt 2)", submit(BASE_FORM))

    show(
        "Bay 1: assignment_id khong ton tai -> 404",
        submit(dict(BASE_FORM, assignment_id="999")),
    )

    show(
        "Bay 2: assignment da dong (assignment_id=2) -> 409",
        submit(dict(BASE_FORM, assignment_id="2")),
    )

    show("Nop lan 3 de chuan bi cho bay 3 (attempt 3)", submit(BASE_FORM))
    show("Bay 3: nop lan thu 4 -> 409 MAX_ATTEMPTS_REACHED", submit(BASE_FORM))

    show(
        "Bay 4: ten file chua duong dan (path traversal) -> luu an toan, khong ghi ra ngoai storage/",
        submit(
            dict(BASE_FORM, student_id="SV000456"),
            filename="../../../etc/passwd.zip",
        ),
    )

    show(
        "Bay 5: sai phan mo rong .rar -> 400 INVALID_EXTENSION",
        submit(dict(BASE_FORM, student_id="SV000789"), filename="project.rar"),
    )

    show(
        "Bay 6: file vuot kich thuoc (21MB > 20MB) -> 400 FILE_TOO_LARGE, khong ghi do dang",
        submit(
            dict(BASE_FORM, student_id="SV000111"),
            content=make_zip(21 * 1024 * 1024),
        ),
    )

    show(
        "Case bo sung: file rong -> 400 EMPTY_FILE",
        submit(dict(BASE_FORM, student_id="SV000222"), content=b""),
    )

with patch("app.clock.get_now", return_value=AFTER_DEADLINE):
    show(
        "Case bo sung: het han nop bai -> 409 DEADLINE_PASSED",
        submit(dict(BASE_FORM, student_id="SV000333")),
    )

with patch("app.clock.get_now", return_value=BEFORE_DEADLINE), \
     patch("app.storage.shutil.move", side_effect=OSError("Disk full (simulated)")):
    show(
        "Bay 7: loi I/O khi ghi file (gia lap disk full) -> 500 STORAGE_ERROR, khong ghi nhan, khong rac",
        submit(dict(BASE_FORM, student_id="SV000444")),
    )
    print("Staging con lai ngay sau bay 7:", list(STAGING_DIR.iterdir()))
    print("So attempt da ghi nhan cho SV000444:", repository.count_attempts("SV000444", 1))

print("\n--- Cay thu muc storage/ sau toan bo test (khong con file rac trong staging) ---")
import subprocess
print(subprocess.run(["find", str(STORAGE_ROOT), "-type", "f"], capture_output=True, text=True).stdout)
print("Staging con lai:", list(STAGING_DIR.iterdir()))
