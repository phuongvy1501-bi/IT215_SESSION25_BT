import os
import shutil
import uuid

from fastapi import UploadFile

from app.core import config
from app.core.exceptions import FileException, StorageException


def dam_bao_thu_muc_ton_tai():
    os.makedirs(config.TEMP_DIR, exist_ok=True)
    os.makedirs(config.DOCUMENT_DIR, exist_ok=True)
    os.makedirs(config.IMAGE_DIR, exist_ok=True)


def lay_nhom_file(loai_tai_lieu: str) -> str:
    if loai_tai_lieu in config.DOCUMENT_LOAI_TAI_LIEU:
        return "tai_lieu"
    return "hinh_anh"


def lay_thu_muc_theo_nhom(nhom_file: str) -> str:
    return config.DOCUMENT_DIR if nhom_file == "tai_lieu" else config.IMAGE_DIR


def lay_phan_mo_rong(ten_file_goc: str) -> str:
    if not ten_file_goc or not ten_file_goc.strip():
        raise FileException("File khong co ten.")
    _, ext = os.path.splitext(ten_file_goc)
    ext = ext.lower().strip()
    if not ext:
        raise FileException("File khong co phan mo rong hop le.")
    return ext


def kiem_tra_dinh_dang(loai_tai_lieu: str, ext: str):
    nhom_file = lay_nhom_file(loai_tai_lieu)
    dinh_dang_cho_phep = (
        config.DOCUMENT_EXTENSIONS if nhom_file == "tai_lieu" else config.IMAGE_EXTENSIONS
    )
    if ext not in dinh_dang_cho_phep:
        raise FileException(
            f"Dinh dang '{ext}' khong duoc phep voi loai tai lieu '{loai_tai_lieu}'. "
            f"Cac dinh dang cho phep: {', '.join(sorted(dinh_dang_cho_phep))}."
        )


def kiem_tra_kich_thuoc(loai_tai_lieu: str, kich_thuoc: int):
    if kich_thuoc <= 0:
        raise FileException("File rong, khong the tai len.")
    nhom_file = lay_nhom_file(loai_tai_lieu)
    gioi_han = (
        config.MAX_DOCUMENT_SIZE_BYTES
        if nhom_file == "tai_lieu"
        else config.MAX_IMAGE_SIZE_BYTES
    )
    if kich_thuoc > gioi_han:
        raise FileException(
            f"Kich thuoc file vuot qua gioi han cho phep ({gioi_han // (1024 * 1024)}MB)."
        )


def sinh_ten_file_duy_nhat(ext: str) -> str:
    return f"{uuid.uuid4().hex}{ext}"


def luu_file_tam(upload_file: UploadFile, ten_file_moi: str) -> str:
    dam_bao_thu_muc_ton_tai()
    duong_dan_tam = os.path.join(config.TEMP_DIR, ten_file_moi)
    try:
        with open(duong_dan_tam, "wb") as f:
            shutil.copyfileobj(upload_file.file, f)
    except OSError as loi:
        raise StorageException(f"Khong the luu file tam: {loi}")
    return duong_dan_tam


def chuyen_sang_thu_muc_chinh_thuc(duong_dan_tam: str, nhom_file: str, ten_file_moi: str) -> str:
    thu_muc_dich = lay_thu_muc_theo_nhom(nhom_file)
    duong_dan_chinh_thuc = os.path.join(thu_muc_dich, ten_file_moi)
    try:
        shutil.move(duong_dan_tam, duong_dan_chinh_thuc)
    except OSError as loi:
        xoa_file_neu_ton_tai(duong_dan_tam)
        raise StorageException(f"Khong the chuyen file sang thu muc chinh thuc: {loi}")
    return duong_dan_chinh_thuc


def xoa_file_neu_ton_tai(duong_dan: str):
    if duong_dan and os.path.exists(duong_dan):
        os.remove(duong_dan)


def lay_duong_dan_an_toan(duong_dan_luu: str) -> str:
    duong_dan_goc = os.path.abspath(config.BASE_STORAGE_DIR)
    duong_dan_day_du = os.path.abspath(duong_dan_luu)
    if os.path.commonpath([duong_dan_goc, duong_dan_day_du]) != duong_dan_goc:
        raise FileException("Duong dan file khong hop le.")
    if not os.path.exists(duong_dan_day_du):
        raise FileException("File khong ton tai tren server.")
    return duong_dan_day_du
