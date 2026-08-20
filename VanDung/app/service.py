"""
service.py
----------
Điều phối toàn bộ luồng nghiệp vụ "nộp bài tập", đúng thứ tự các bước đã
thiết kế ở Phần A3:

1. Kiểm tra dữ liệu sinh viên.
2. Tìm bài tập (404 nếu không tồn tại).
3. Kiểm tra trạng thái mở + hạn nộp (409 nếu vi phạm).
4. Đếm số lần đã nộp, xác định attempt tiếp theo (409 nếu vượt quá).
5. Kiểm tra file: tên, phần mở rộng (400 nếu sai).
6. Lưu file vào staging theo chunk (400 nếu rỗng/quá lớn, 500 nếu lỗi I/O).
7. Sinh tên lưu trữ an toàn + di chuyển sang thư mục chính thức.
8. Chỉ SAU KHI file đã nằm ở thư mục chính thức mới ghi nhận submission.
9. Trả kết quả.

Mỗi bước kiểm tra được đặt càng sớm càng tốt để tránh làm việc thừa
(vd: không đọc file nếu bài tập đã đóng hoặc đã hết lượt nộp).
"""

from fastapi import UploadFile

from app import clock
from app.validators import validate_student_id, normalize_student_name
from app.assignment_rules import (
    get_assignment_or_raise,
    check_assignment_open,
    check_deadline,
)
from app.submissions_repository import repository, SubmissionRecord
from app.file_validators import validate_filename_present, validate_extension, max_size_bytes
from app.file_naming import generate_stored_filename
from app.storage import save_upload_to_staging, commit_to_final_path
from app.schemas import SubmissionResponse, SubmissionData


async def submit_assignment(
    student_id: str,
    student_name: str,
    assignment_id: int,
    note: str | None,
    submission_file: UploadFile,
) -> SubmissionResponse:
    # 1. Dữ liệu sinh viên
    student_id = validate_student_id(student_id)
    student_name = normalize_student_name(student_name)

    # 2. Bài tập phải tồn tại
    assignment = get_assignment_or_raise(assignment_id)

    # 3. Trạng thái mở + hạn nộp
    check_assignment_open(assignment)
    check_deadline(assignment, now=clock.get_now())

    # 4. Số lần đã nộp
    attempt = repository.check_can_submit(student_id, assignment_id)

    # 5. Kiểm tra file (tên + phần mở rộng) trước khi đọc nội dung
    validate_filename_present(submission_file.filename)
    extension = validate_extension(submission_file.filename, assignment)

    # 6. Lưu vào staging theo chunk (rỗng / quá lớn / lỗi I/O được xử lý ở đây)
    staging_path, file_size = await save_upload_to_staging(
        submission_file,
        max_bytes=max_size_bytes(assignment),
        max_size_mb=assignment["max_size_mb"],
    )

    # 7. Sinh tên lưu trữ an toàn + commit sang thư mục chính thức
    stored_filename = generate_stored_filename(student_id, assignment_id, attempt, extension)
    final_path = commit_to_final_path(staging_path, assignment_id, student_id, stored_filename)

    # 8. Chỉ ghi nhận submission SAU KHI file đã lưu thành công
    submitted_at = clock.get_now()
    repository.add(
        SubmissionRecord(
            student_id=student_id,
            student_name=student_name,
            assignment_id=assignment_id,
            attempt=attempt,
            note=note,
            original_filename=submission_file.filename,
            stored_filename=stored_filename,
            stored_path=str(final_path),
            file_size=file_size,
            submitted_at=submitted_at,
        )
    )

    # 9. Trả kết quả
    return SubmissionResponse(
        data=SubmissionData(
            student_id=student_id,
            assignment_id=assignment_id,
            attempt=attempt,
            original_filename=submission_file.filename,
            stored_filename=stored_filename,
            file_size=file_size,
            submitted_at=submitted_at,
        )
    )
