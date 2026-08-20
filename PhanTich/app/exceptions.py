"""
exceptions.py
-------------
Các exception nghiệp vụ riêng của hệ thống, tách biệt khỏi HTTPException
của FastAPI để logic (storage, validators) không phụ thuộc framework web.
Router sẽ là nơi duy nhất chuyển đổi các exception này sang HTTP response.
"""


class AppError(Exception):
    """Lớp cha cho mọi lỗi nghiệp vụ, mang theo mã lỗi và HTTP status tương ứng."""

    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class InvalidEmailError(AppError):
    def __init__(self):
        super().__init__("INVALID_EMAIL", "Email không hợp lệ", 400)


class DuplicateApplicationError(AppError):
    def __init__(self):
        super().__init__(
            "DUPLICATE_APPLICATION",
            "Ứng viên đã nộp hồ sơ cho vị trí này",
            409,
        )


class InvalidFileTypeError(AppError):
    def __init__(self, field: str):
        code = "INVALID_CV_TYPE" if field == "cv" else "INVALID_AVATAR_TYPE"
        super().__init__(code, f"Định dạng file {field} không hợp lệ", 415)


class InvalidFileContentError(AppError):
    def __init__(self, field: str):
        code = "INVALID_CV_CONTENT" if field == "cv" else "INVALID_AVATAR_CONTENT"
        super().__init__(
            code,
            f"Nội dung file {field} không khớp với định dạng khai báo (có thể bị giả mạo đuôi file)",
            415,
        )


class FileTooLargeError(AppError):
    def __init__(self, field: str, max_size: int):
        code = "CV_TOO_LARGE" if field == "cv" else "AVATAR_TOO_LARGE"
        super().__init__(
            code,
            f"File {field} vượt quá kích thước cho phép ({max_size // (1024*1024)}MB)",
            413,
        )


class StorageError(AppError):
    def __init__(self, detail: str = ""):
        super().__init__("STORAGE_ERROR", f"Lỗi lưu trữ file: {detail}", 500)
