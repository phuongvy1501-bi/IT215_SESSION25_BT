class AppException(Exception):
    def __init__(self, status_code: int, message: str, error: str):
        self.status_code = status_code
        self.message = message
        self.error = error
        super().__init__(message)


class ValidationException(AppException):
    def __init__(self, message: str):
        super().__init__(status_code=400, message=message, error="VALIDATION_ERROR")


class NotFoundException(AppException):
    def __init__(self, message: str):
        super().__init__(status_code=404, message=message, error="NOT_FOUND")


class FileException(AppException):
    def __init__(self, message: str):
        super().__init__(status_code=400, message=message, error="FILE_ERROR")


class StorageException(AppException):
    def __init__(self, message: str):
        super().__init__(status_code=500, message=message, error="STORAGE_ERROR")
