from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.response_utils import build_response
from app.schemas.document import TaiLieuResponse
from app.services import document_service, file_service

router = APIRouter(prefix="/files", tags=["Tai lieu"])


@router.post("/upload")
def tai_len_file(
    request: Request,
    ho_ten: str = Form(...),
    email: str = Form(...),
    ma_sinh_vien: str = Form(...),
    loai_tai_lieu: str = Form(...),
    tieu_de: str = Form(...),
    mo_ta: str | None = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    tai_lieu = document_service.tai_len_tai_lieu(
        db, ho_ten, email, ma_sinh_vien, loai_tai_lieu, tieu_de, mo_ta, file
    )
    return build_response(
        status_code=201,
        message="Tai len tai lieu thanh cong.",
        error=None,
        data=TaiLieuResponse.model_validate(tai_lieu).model_dump(),
        path=str(request.url.path),
    )


@router.get("")
def lay_danh_sach_file(
    request: Request,
    loai_tai_lieu: str | None = None,
    ma_sinh_vien: str | None = None,
    db: Session = Depends(get_db),
):
    danh_sach = document_service.lay_danh_sach_tai_lieu(db, loai_tai_lieu, ma_sinh_vien)
    return build_response(
        status_code=200,
        message="Lay danh sach tai lieu thanh cong.",
        error=None,
        data=[TaiLieuResponse.model_validate(tl).model_dump() for tl in danh_sach],
        path=str(request.url.path),
    )


@router.get("/{file_id}")
def xem_thong_tin_file(file_id: int, request: Request, db: Session = Depends(get_db)):
    tai_lieu = document_service.lay_tai_lieu_theo_id(db, file_id)
    return build_response(
        status_code=200,
        message="Lay thong tin tai lieu thanh cong.",
        error=None,
        data=TaiLieuResponse.model_validate(tai_lieu).model_dump(),
        path=str(request.url.path),
    )


@router.get("/{file_id}/download")
def tai_file(file_id: int, db: Session = Depends(get_db)):
    tai_lieu = document_service.lay_tai_lieu_theo_id(db, file_id)
    duong_dan_an_toan = file_service.lay_duong_dan_an_toan(tai_lieu.duong_dan_file)
    return FileResponse(
        path=duong_dan_an_toan,
        filename=tai_lieu.ten_file_goc,
        media_type="application/octet-stream",
    )


@router.delete("/{file_id}")
def xoa_file(file_id: int, request: Request, db: Session = Depends(get_db)):
    document_service.xoa_tai_lieu(db, file_id)
    return build_response(
        status_code=200,
        message="Xoa tai lieu thanh cong.",
        error=None,
        data={"id": file_id},
        path=str(request.url.path),
    )
