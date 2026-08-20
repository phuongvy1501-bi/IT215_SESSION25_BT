"""
schemas.py
----------
Các model Pydantic dùng để validate dữ liệu form đầu vào và định hình
response trả về cho client.
"""

from pydantic import BaseModel, EmailStr, field_validator


class ApplicationForm(BaseModel):
    """Dữ liệu form (không bao gồm file) của một hồ sơ ứng tuyển."""

    full_name: str
    email: EmailStr
    phone: str
    position: str

    @field_validator("full_name")
    @classmethod
    def full_name_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Họ tên không được để trống")
        return v.strip()

    @field_validator("phone")
    @classmethod
    def phone_valid(cls, v: str) -> str:
        digits = v.strip().replace(" ", "").replace("-", "")
        if not digits.isdigit() or not (9 <= len(digits) <= 11):
            raise ValueError("Số điện thoại không hợp lệ")
        return digits

    @field_validator("position")
    @classmethod
    def position_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Vị trí ứng tuyển không được để trống")
        return v.strip()


class ApplicationResponse(BaseModel):
    """Response trả về khi tạo hồ sơ thành công."""

    application_id: str
    status: str = "success"


class ErrorResponse(BaseModel):
    """Response chuẩn hoá khi có lỗi."""

    code: str
    message: str
