"""
schemas.py
----------
Model cho response trả về client. Dữ liệu form được nhận trực tiếp qua
Form(...) trong router (không dùng Pydantic model cho input vì FastAPI
xử lý multipart/form-data tốt hơn khi khai báo Form từng trường riêng lẻ).
"""

from datetime import datetime

from pydantic import BaseModel


class SubmissionData(BaseModel):
    student_id: str
    assignment_id: int
    attempt: int
    original_filename: str
    stored_filename: str
    file_size: int
    submitted_at: datetime


class SubmissionResponse(BaseModel):
    success: bool = True
    message: str = "Submission uploaded successfully"
    data: SubmissionData


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    success: bool = False
    error: ErrorDetail
