from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.response_utils import build_response
from app.services import document_service

router = APIRouter(prefix="/storage", tags=["Luu tru"])


@router.get("/statistics")
def thong_ke_luu_tru(request: Request, db: Session = Depends(get_db)):
    thong_ke = document_service.thong_ke_luu_tru(db)
    return build_response(
        status_code=200,
        message="Lay thong ke luu tru thanh cong.",
        error=None,
        data=thong_ke,
        path=str(request.url.path),
    )
