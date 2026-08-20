"""
main.py
-------
Điểm khởi chạy ứng dụng. Chỉ chịu trách nhiệm:
- Khởi tạo FastAPI app
- Đảm bảo thư mục lưu trữ tồn tại
- Gắn (mount) router

Chạy thử: uvicorn app.main:app --reload
"""

from fastapi import FastAPI

from app.config import ensure_directories
from app.routers.applications import router as applications_router

ensure_directories()

app = FastAPI(
    title="Hệ thống quản lý hồ sơ tuyển dụng",
    description="API nhận hồ sơ ứng tuyển gồm CV và ảnh đại diện",
    version="1.0.0",
)

app.include_router(applications_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
