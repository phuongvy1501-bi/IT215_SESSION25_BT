from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.database import init_db
from app.core.exceptions import AppException
from app.core.response_utils import build_response
from app.services.file_service import dam_bao_thu_muc_ton_tai
from app.routers import document, storage

app = FastAPI(title="Smart File Submission Portal - Tai lieu hoc tap")


@app.on_event("startup")
def khoi_dong():
    dam_bao_thu_muc_ton_tai()
    init_db()


@app.exception_handler(AppException)
def xu_ly_app_exception(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content=build_response(
            status_code=exc.status_code,
            message=exc.message,
            error=exc.error,
            data=None,
            path=str(request.url.path),
        ),
    )


@app.exception_handler(RequestValidationError)
def xu_ly_loi_validation(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content=build_response(
            status_code=422,
            message="Du lieu gui len khong hop le.",
            error=exc.errors(),
            data=None,
            path=str(request.url.path),
        ),
    )


@app.exception_handler(Exception)
def xu_ly_loi_khong_xac_dinh(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content=build_response(
            status_code=500,
            message="Da xay ra loi khong xac dinh phia server.",
            error=str(exc),
            data=None,
            path=str(request.url.path),
        ),
    )


app.include_router(document.router)
app.include_router(storage.router)


@app.get("/")
def kiem_tra_hoat_dong():
    return {"message": "Smart File Submission Portal dang hoat dong."}
