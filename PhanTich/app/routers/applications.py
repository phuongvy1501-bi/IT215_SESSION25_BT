"""
routers/applications.py
------------------------
Lớp HTTP: nhận request, gọi service, chuyển đổi exception nghiệp vụ
(app.exceptions.AppError) sang HTTPException chuẩn của FastAPI.
Không chứa logic nghiệp vụ hay logic lưu file — chỉ là lớp giao tiếp.
"""

from fastapi import APIRouter, Form, UploadFile, File, HTTPException

from app.schemas import ApplicationForm, ApplicationResponse
from app.exceptions import AppError
from app.service import create_application

router = APIRouter(prefix="/applications", tags=["applications"])


@router.post("", response_model=ApplicationResponse, status_code=201)
async def submit_application(
    full_name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...),
    position: str = Form(...),
    cv_file: UploadFile = File(...),
    avatar_file: UploadFile = File(...),
):
    try:
        form = ApplicationForm(
            full_name=full_name, email=email, phone=phone, position=position
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail={"code": "INVALID_FORM", "message": str(e)})

    try:
        return await create_application(form, cv_file, avatar_file)
    except AppError as e:
        raise HTTPException(
            status_code=e.status_code,
            detail={"code": e.code, "message": e.message},
        )
