"""
service.py
----------
Điều phối toàn bộ luồng nghiệp vụ "tạo hồ sơ ứng tuyển":
form validate -> check trùng -> lưu CV (staging) -> lưu ảnh (staging)
-> commit -> ghi DB -> rollback nếu lỗi ở bất kỳ bước nào.

Đây là nơi duy nhất "biết" toàn bộ quy trình; router chỉ gọi vào đây,
storage/validators/db không biết gì về nhau.
"""

from fastapi import UploadFile

from app.config import CV_MAX_SIZE, AVATAR_MAX_SIZE
from app.schemas import ApplicationForm, ApplicationResponse
from app.storage import StagingSession
from app.validators import (
    validate_cv_extension,
    validate_avatar_extension,
    validate_cv_content,
    validate_avatar_content,
)
from app.db import repository, ApplicationRecord
from app.exceptions import StorageError


async def create_application(
    form: ApplicationForm,
    cv_file: UploadFile,
    avatar_file: UploadFile,
) -> ApplicationResponse:
    # 1. Kiểm tra trùng hồ sơ TRƯỚC khi đụng tới file, tránh lưu file vô ích.
    repository.check_not_duplicate(form.email, form.position)

    # 2. Kiểm tra đuôi file sớm, tránh tốn công đọc file sai định dạng.
    cv_ext = validate_cv_extension(cv_file.filename)
    avatar_ext = validate_avatar_extension(avatar_file.filename)

    # 3. Toàn bộ thao tác file diễn ra trong 1 staging session,
    #    đảm bảo dọn dẹp tự động dù thành công hay thất bại.
    with StagingSession() as session:
        cv_temp_path = await session.save_chunked(
            cv_file, "cv", cv_ext, CV_MAX_SIZE
        )
        validate_cv_content(cv_temp_path, cv_ext)

        avatar_temp_path = await session.save_chunked(
            avatar_file, "avatar", avatar_ext, AVATAR_MAX_SIZE
        )
        validate_avatar_content(avatar_temp_path, avatar_ext)

        # 4. Cả hai file đã pass toàn bộ kiểm tra -> commit sang thư mục chính thức.
        final_path = session.commit()

        cv_final_path = final_path / f"cv{cv_ext}"
        avatar_final_path = final_path / f"avatar{avatar_ext}"

        # 5. Ghi DB; nếu lỗi, rollback (xóa) thư mục chính thức vừa commit.
        try:
            repository.insert(
                ApplicationRecord(
                    application_id=session.application_id,
                    full_name=form.full_name,
                    email=form.email,
                    phone=form.phone,
                    position=form.position,
                    cv_path=str(cv_final_path),
                    avatar_path=str(avatar_final_path),
                )
            )
        except Exception:
            session.rollback_final()
            raise StorageError("Không thể ghi nhận hồ sơ vào cơ sở dữ liệu")

    return ApplicationResponse(application_id=session.application_id)
