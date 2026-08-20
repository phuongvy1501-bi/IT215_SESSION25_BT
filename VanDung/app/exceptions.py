"""
exceptions.py
-------------
Exception nghiệp vụ riêng, mang theo status_code + code + message.
Router là nơi DUY NHẤT chuyển các exception này thành HTTPException,
giúp validators/service/storage không phụ thuộc FastAPI.
"""


class AppError(Exception):
    def __init__(self, code: str, message: str, status_code: int):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


# --- Lỗi dữ liệu sinh viên ---
class InvalidStudentIdError(AppError):
    def __init__(self):
        super().__init__(
            "INVALID_STUDENT_ID",
            "student_id không hợp lệ, đúng định dạng phải là SV + 6 chữ số (VD: SV000123)",
            400,
        )


class InvalidStudentNameError(AppError):
    def __init__(self):
        super().__init__("INVALID_STUDENT_NAME", "Họ tên sinh viên không được để trống", 400)


# --- Lỗi bài tập ---
class AssignmentNotFoundError(AppError):
    def __init__(self, assignment_id: int):
        super().__init__(
            "ASSIGNMENT_NOT_FOUND", f"Không tìm thấy bài tập có id={assignment_id}", 404
        )


class AssignmentClosedError(AppError):
    def __init__(self):
        super().__init__("ASSIGNMENT_CLOSED", "Bài tập hiện đã đóng, không nhận bài nộp", 409)


class DeadlinePassedError(AppError):
    def __init__(self):
        super().__init__("DEADLINE_PASSED", "Đã quá hạn nộp bài tập", 409)


class MaxAttemptsReachedError(AppError):
    def __init__(self, max_attempts: int):
        super().__init__(
            "MAX_ATTEMPTS_REACHED",
            f"Sinh viên đã nộp tối đa {max_attempts} lần cho bài tập này",
            409,
        )


# --- Lỗi file ---
class EmptyFilenameError(AppError):
    def __init__(self):
        super().__init__("EMPTY_FILENAME", "File nộp bài không có tên", 400)


class EmptyFileError(AppError):
    def __init__(self):
        super().__init__("EMPTY_FILE", "File nộp bài rỗng, không có nội dung", 400)


class InvalidExtensionError(AppError):
    def __init__(self, ext: str, allowed: list[str]):
        super().__init__(
            "INVALID_EXTENSION",
            f"Định dạng file '{ext}' không được chấp nhận, chỉ chấp nhận: {', '.join(allowed)}",
            400,
        )


class FileTooLargeError(AppError):
    def __init__(self, max_size_mb: int):
        super().__init__(
            "FILE_TOO_LARGE", f"File vượt quá kích thước cho phép ({max_size_mb}MB)", 400
        )


class StorageWriteError(AppError):
    def __init__(self, detail: str = ""):
        super().__init__("STORAGE_ERROR", f"Lỗi khi lưu file: {detail}", 500)
