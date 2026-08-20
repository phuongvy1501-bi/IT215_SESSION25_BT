"""
main.py
-------
Điểm khởi chạy ứng dụng.

Chạy thử: uvicorn app.main:app --reload
Swagger UI: http://localhost:8000/docs
"""

from fastapi import FastAPI

from app.config import ensure_directories
from app.routers.submissions import router as submissions_router

ensure_directories()

app = FastAPI(
    title="Module nộp bài tập trực tuyến",
    description="API cho phép sinh viên nộp bài tập trực tuyến, thay thế cho việc gửi qua email/nhóm chat",
    version="1.0.0",
)

app.include_router(submissions_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
