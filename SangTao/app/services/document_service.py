import re

from fastapi import UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core import config
from app.core.exceptions import ValidationException, NotFoundException
from app.models.document import TaiLieu
from app.services import file_service

MAU_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def chuan_hoa_chuoi(gia_tri: str) -> str:
    return gia_tri.strip() if gia_tri else ""


def kiem_tra_truong_bat_buoc(gia_tri: str, ten_truong: str) -> str:
    gia_tri_chuan_hoa = chuan_hoa_chuoi(gia_tri)
    if not gia_tri_chuan_hoa:
        raise ValidationException(f"Truong '{ten_truong}' la bat buoc va khong duoc de trong.")
    return gia_tri_chuan_hoa


def kiem_tra_va_chuan_hoa_email(email: str) -> str:
    email_chuan_hoa = chuan_hoa_chuoi(email).lower()
    if not email_chuan_hoa:
        raise ValidationException("Truong 'email' la bat buoc va khong duoc de trong.")
    if not MAU_EMAIL.match(email_chuan_hoa):
        raise ValidationException("Dinh dang email khong hop le.")
    return email_chuan_hoa


def kiem_tra_loai_tai_lieu(loai_tai_lieu: str) -> str:
    loai_chuan_hoa = chuan_hoa_chuoi(loai_tai_lieu).upper()
    if not loai_chuan_hoa:
        raise ValidationException("Truong 'loai_tai_lieu' la bat buoc va khong duoc de trong.")
    if loai_chuan_hoa not in config.ALL_LOAI_TAI_LIEU:
        raise ValidationException(
            f"Loai tai lieu '{loai_tai_lieu}' khong ton tai. "
            f"Cac loai hop le: {', '.join(sorted(config.ALL_LOAI_TAI_LIEU))}."
        )
    return loai_chuan_hoa


def tai_len_tai_lieu(
    db: Session,
    ho_ten: str,
    email: str,
    ma_sinh_vien: str,
    loai_tai_lieu: str,
    tieu_de: str,
    mo_ta: str | None,
    file: UploadFile,
) -> TaiLieu:
    ho_ten = kiem_tra_truong_bat_buoc(ho_ten, "ho_ten")
    email = kiem_tra_va_chuan_hoa_email(email)
    ma_sinh_vien = kiem_tra_truong_bat_buoc(ma_sinh_vien, "ma_sinh_vien")
    loai_tai_lieu = kiem_tra_loai_tai_lieu(loai_tai_lieu)
    tieu_de = kiem_tra_truong_bat_buoc(tieu_de, "tieu_de")
    mo_ta_chuan_hoa = chuan_hoa_chuoi(mo_ta) or None

    ext = file_service.lay_phan_mo_rong(file.filename)
    file_service.kiem_tra_dinh_dang(loai_tai_lieu, ext)

    noi_dung = file.file.read()
    kich_thuoc = len(noi_dung)
    file.file.seek(0)
    file_service.kiem_tra_kich_thuoc(loai_tai_lieu, kich_thuoc)

    nhom_file = file_service.lay_nhom_file(loai_tai_lieu)
    ten_file_moi = file_service.sinh_ten_file_duy_nhat(ext)

    duong_dan_tam = file_service.luu_file_tam(file, ten_file_moi)
    duong_dan_chinh_thuc = file_service.chuyen_sang_thu_muc_chinh_thuc(
        duong_dan_tam, nhom_file, ten_file_moi
    )

    try:
        tai_lieu = TaiLieu(
            ho_ten=ho_ten,
            email=email,
            ma_sinh_vien=ma_sinh_vien,
            loai_tai_lieu=loai_tai_lieu,
            tieu_de=tieu_de,
            mo_ta=mo_ta_chuan_hoa,
            ten_file_goc=file.filename,
            ten_file_luu=ten_file_moi,
            duong_dan_file=duong_dan_chinh_thuc,
            nhom_file=nhom_file,
            kich_thuoc_file=kich_thuoc,
        )
        db.add(tai_lieu)
        db.commit()
        db.refresh(tai_lieu)
        return tai_lieu
    except Exception:
        db.rollback()
        file_service.xoa_file_neu_ton_tai(duong_dan_chinh_thuc)
        raise


def lay_danh_sach_tai_lieu(db: Session, loai_tai_lieu: str | None, ma_sinh_vien: str | None):
    truy_van = db.query(TaiLieu)
    if loai_tai_lieu:
        truy_van = truy_van.filter(TaiLieu.loai_tai_lieu == loai_tai_lieu.upper())
    if ma_sinh_vien:
        truy_van = truy_van.filter(TaiLieu.ma_sinh_vien == ma_sinh_vien)
    return truy_van.order_by(TaiLieu.thoi_gian_upload.desc()).all()


def lay_tai_lieu_theo_id(db: Session, file_id: int) -> TaiLieu:
    tai_lieu = db.query(TaiLieu).filter(TaiLieu.id == file_id).first()
    if not tai_lieu:
        raise NotFoundException(f"Khong tim thay tai lieu voi id = {file_id}.")
    return tai_lieu


def xoa_tai_lieu(db: Session, file_id: int):
    tai_lieu = lay_tai_lieu_theo_id(db, file_id)
    file_service.xoa_file_neu_ton_tai(tai_lieu.duong_dan_file)
    db.delete(tai_lieu)
    db.commit()


def thong_ke_luu_tru(db: Session):
    tong_so_file = db.query(func.count(TaiLieu.id)).scalar() or 0
    tong_dung_luong = db.query(func.sum(TaiLieu.kich_thuoc_file)).scalar() or 0

    thong_ke_theo_loai = (
        db.query(
            TaiLieu.loai_tai_lieu,
            func.count(TaiLieu.id),
            func.sum(TaiLieu.kich_thuoc_file),
        )
        .group_by(TaiLieu.loai_tai_lieu)
        .all()
    )

    return {
        "tong_so_file": tong_so_file,
        "tong_dung_luong": tong_dung_luong,
        "thong_ke_theo_loai": [
            {
                "loai_tai_lieu": loai,
                "so_luong": so_luong,
                "tong_dung_luong": dung_luong or 0,
            }
            for loai, so_luong, dung_luong in thong_ke_theo_loai
        ],
    }
