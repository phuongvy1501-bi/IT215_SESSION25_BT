from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TaiLieuResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ho_ten: str
    email: str
    ma_sinh_vien: str
    loai_tai_lieu: str
    tieu_de: str
    mo_ta: str | None
    ten_file_goc: str
    nhom_file: str
    kich_thuoc_file: int
    thoi_gian_upload: datetime


class LoaiTaiLieuThongKe(BaseModel):
    loai_tai_lieu: str
    so_luong: int
    tong_dung_luong: int


class ThongKeLuuTruResponse(BaseModel):
    tong_so_file: int
    tong_dung_luong: int
    thong_ke_theo_loai: list[LoaiTaiLieuThongKe]
