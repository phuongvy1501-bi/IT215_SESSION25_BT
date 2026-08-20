from datetime import datetime

from sqlalchemy import String, Integer, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class TaiLieu(Base):
    __tablename__ = "tai_lieu"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ho_ten: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(150), nullable=False)
    ma_sinh_vien: Mapped[str] = mapped_column(String(50), nullable=False)
    loai_tai_lieu: Mapped[str] = mapped_column(String(50), nullable=False)
    tieu_de: Mapped[str] = mapped_column(String(255), nullable=False)
    mo_ta: Mapped[str] = mapped_column(String(1000), nullable=True)

    ten_file_goc: Mapped[str] = mapped_column(String(255), nullable=False)
    ten_file_luu: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    duong_dan_file: Mapped[str] = mapped_column(String(500), nullable=False)
    nhom_file: Mapped[str] = mapped_column(String(20), nullable=False)
    kich_thuoc_file: Mapped[int] = mapped_column(Integer, nullable=False)

    thoi_gian_upload: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
