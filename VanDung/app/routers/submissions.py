"""
routers/submissions.py
-----------------------
Lớp HTTP: nhận multipart/form-data, gọi service, chuyển AppError sang
HTTPException. Không chứa logic nghiệp vụ.
"""

from fastapi import APIRouter, Form, UploadFile, File, HTTPException

from app.exceptions import AppError
from app.schemas import SubmissionResponse
from app.service import submit_assignment

router = APIRouter(prefix="/submissions", tags=["submissions"])


@router.post("", response_model=SubmissionResponse, status_code=201)
async def create_submission(
    student_id: str = Form(...),
    student_name: str = Form(...),
    assignment_id: int = Form(...),
    note: str | None = Form(None),
    submission_file: UploadFile = File(...),
):
    try:
        return await submit_assignment(
            student_id=student_id,
            student_name=student_name,
            assignment_id=assignment_id,
            note=note,
            submission_file=submission_file,
        )
    except AppError as e:
        raise HTTPException(
            status_code=e.status_code,
            detail={"success": False, "error": {"code": e.code, "message": e.message}},
        )
